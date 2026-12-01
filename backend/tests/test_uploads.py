import io
import stat
import zipfile

import pytest
from fastapi.testclient import TestClient

from backend.app.core.config import Settings
from backend.app.main import create_app
from backend.app.uploads.security import (
    ArchiveSecurityError,
    validate_archive,
    validate_member_name,
)
from backend.app.uploads.storage import UploadStore


def make_zip(files: dict[str, bytes]) -> bytes:
    buffer = io.BytesIO()

    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, content in files.items():
            archive.writestr(name, content)

    return buffer.getvalue()


@pytest.fixture
def client(tmp_path):
    app = create_app(
        Settings(
            environment="test",
            max_upload_bytes=1_000_000,
        )
    )

    app.state.upload_store = UploadStore(tmp_path / "uploads")

    with TestClient(app) as test_client:
        yield test_client


def test_valid_upload(client):
    payload = make_zip(
        {
            "src/main.py": b"print('hello')",
            "tests/test_main.py": b"def test_ok(): assert True",
        }
    )

    response = client.post(
        "/api/v1/uploads",
        content=payload,
        headers={"Content-Type": "application/zip"},
    )

    assert response.status_code == 201

    result = response.json()

    assert result["file_count"] == 2
    assert result["status"] == "quarantined"
    assert len(result["sha256"]) == 64


def test_upload_inspection_requires_token(client):
    payload = make_zip({"main.py": b"pass"})

    created = client.post(
        "/api/v1/uploads",
        content=payload,
        headers={"Content-Type": "application/zip"},
    ).json()

    upload_id = created["upload_id"]

    unauthorized = client.get(f"/api/v1/uploads/{upload_id}")

    assert unauthorized.status_code == 404

    authorized = client.get(
        f"/api/v1/uploads/{upload_id}",
        headers={"X-Upload-Token": created["access_token"]},
    )

    assert authorized.status_code == 200
    assert authorized.json()["file_count"] == 1
    assert "token" not in authorized.json()


def test_delete_upload(client):
    payload = make_zip({"main.py": b"pass"})

    created = client.post(
        "/api/v1/uploads",
        content=payload,
        headers={"Content-Type": "application/zip"},
    ).json()

    upload_id = created["upload_id"]
    headers = {"X-Upload-Token": created["access_token"]}

    response = client.delete(
        f"/api/v1/uploads/{upload_id}",
        headers=headers,
    )

    assert response.status_code == 204

    missing = client.get(
        f"/api/v1/uploads/{upload_id}",
        headers=headers,
    )

    assert missing.status_code == 404


def test_empty_upload_rejected(client):
    response = client.post(
        "/api/v1/uploads",
        content=b"",
        headers={"Content-Type": "application/zip"},
    )

    assert response.status_code == 400


def test_invalid_zip_rejected(client):
    response = client.post(
        "/api/v1/uploads",
        content=b"not a zip file",
        headers={"Content-Type": "application/zip"},
    )

    assert response.status_code == 422


def test_unsupported_content_type(client):
    response = client.post(
        "/api/v1/uploads",
        content=b"data",
        headers={"Content-Type": "text/plain"},
    )

    assert response.status_code == 415


def test_upload_size_limit(client):
    response = client.post(
        "/api/v1/uploads",
        content=b"x" * 1_000_001,
        headers={"Content-Type": "application/zip"},
    )

    assert response.status_code == 413


@pytest.mark.parametrize(
    "filename",
    [
        "../escape.py",
        "/absolute.py",
        "C:/windows/file.py",
        "folder/../escape.py",
        "CON",
        "file.py.",
        "folder/file?.py",
    ],
)
def test_unsafe_paths_rejected(tmp_path, filename):
    archive_path = tmp_path / "unsafe.zip"
    archive_path.write_bytes(make_zip({filename: b"data"}))

    with pytest.raises(ArchiveSecurityError):
        validate_archive(archive_path)


def test_zip_bomb_rejected(tmp_path):
    archive_path = tmp_path / "bomb.zip"

    archive_path.write_bytes(make_zip({"large.txt": b"A" * 2_000_000}))

    with pytest.raises(ArchiveSecurityError):
        validate_archive(archive_path)


def test_duplicate_case_insensitive_path_rejected(tmp_path):
    archive_path = tmp_path / "duplicate.zip"

    archive_path.write_bytes(
        make_zip(
            {
                "src/Main.py": b"a",
                "src/main.py": b"b",
            }
        )
    )

    with pytest.raises(ArchiveSecurityError):
        validate_archive(archive_path)


def test_symlink_rejected(tmp_path):
    archive_path = tmp_path / "symlink.zip"

    info = zipfile.ZipInfo("unsafe_link")
    info.create_system = 3
    info.external_attr = (stat.S_IFLNK | 0o777) << 16

    with zipfile.ZipFile(archive_path, "w") as archive:
        archive.writestr(info, "../outside")

    with pytest.raises(ArchiveSecurityError):
        validate_archive(archive_path)


def test_invalid_upload_id_rejected(client):
    response = client.get(
        "/api/v1/uploads/../../etc/passwd",
        headers={"X-Upload-Token": "invalid"},
    )

    assert response.status_code in {404, 405}


def test_invalid_token_rejected(client):
    payload = make_zip({"main.py": b"pass"})

    created = client.post(
        "/api/v1/uploads",
        content=payload,
        headers={"Content-Type": "application/zip"},
    ).json()

    response = client.get(
        f"/api/v1/uploads/{created['upload_id']}",
        headers={"X-Upload-Token": "wrong"},
    )

    assert response.status_code == 404


def test_windows_backslash_path_rejected():
    with pytest.raises(ArchiveSecurityError):
        validate_member_name("folder\\escape.py")
