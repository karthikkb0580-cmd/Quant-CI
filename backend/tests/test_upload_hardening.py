import io
import zipfile

import pytest

from backend.app.uploads.security import (
    ArchiveSecurityError,
    validate_archive,
)
from backend.app.uploads.storage import UploadStore


def make_zip(files):
    buffer = io.BytesIO()

    with zipfile.ZipFile(buffer, "w") as archive:
        for name, content in files:
            archive.writestr(name, content)

    return buffer.getvalue()


@pytest.mark.parametrize(
    "files",
    [
        [("src", b"file"), ("src/main.py", b"code")],
        [("src/main.py", b"code"), ("src", b"file")],
        [("src/main.py", b"code"), ("SRC", b"file")],
        [("folder", b"file"), ("folder/", b"")],
    ],
)
def test_file_directory_collision_rejected(tmp_path, files):
    path = tmp_path / "collision.zip"
    path.write_bytes(make_zip(files))

    with pytest.raises(ArchiveSecurityError):
        validate_archive(path)


def test_normal_nested_project_allowed(tmp_path):
    path = tmp_path / "normal.zip"

    path.write_bytes(
        make_zip(
            [
                ("src/main.py", b"print('ok')"),
                ("tests/test_main.py", b"def test_ok(): pass"),
            ]
        )
    )

    result = validate_archive(path)

    assert result["file_count"] == 2


def test_workspace_usage(tmp_path):
    store = UploadStore(tmp_path / "uploads")

    upload_id, _token, folder = store.create()

    (folder / "test.bin").write_bytes(b"x" * 128)

    assert store.disk_usage() == 128

    store.delete(upload_id)

    assert store.disk_usage() == 0


def test_expired_upload_cleanup(tmp_path):
    import time

    store = UploadStore(tmp_path / "uploads")

    upload_id, token, folder = store.create()

    store.save_metadata(
        upload_id,
        {
            "token": token,
            "expires_at": time.time() - 10,
        },
    )

    store.cleanup_expired()

    assert not folder.exists()
