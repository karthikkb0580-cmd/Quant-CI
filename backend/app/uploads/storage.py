import hashlib
import hmac
import json
import secrets
import shutil
import tempfile
import time
import uuid
from pathlib import Path

from fastapi import HTTPException


SESSION_SECONDS = 3600
MAX_WORKSPACE_BYTES = 2_000_000_000


class UploadStore:
    def __init__(self, root: Path | None = None):
        self.root = Path(root) if root is not None else (
            Path(tempfile.gettempdir()) / "quantci_live_uploads"
        )

        self.root.mkdir(parents=True, exist_ok=True)

    def disk_usage(self) -> int:
        total = 0

        for folder in self.root.iterdir():
            if not folder.is_dir() or folder.is_symlink():
                continue

            for path in folder.rglob("*"):
                if path.is_file() and not path.is_symlink():
                    total += path.stat().st_size

        return total

    def create(self) -> tuple[str, str, Path]:
        upload_id = uuid.uuid4().hex
        token = secrets.token_urlsafe(32)

        folder = self.root / upload_id
        folder.mkdir(mode=0o700)

        return upload_id, token, folder

    def save_metadata(self, upload_id: str, metadata: dict):
        folder = self.root / upload_id
        metadata_path = folder / "metadata.json"

        metadata_path.write_text(
            json.dumps(metadata, separators=(",", ":")),
            encoding="utf-8",
        )

    def get(self, upload_id: str, token: str) -> dict:
        if not isinstance(upload_id, str) or len(upload_id) != 32:
            raise HTTPException(status_code=404, detail="Upload not found")

        if any(character not in "0123456789abcdef" for character in upload_id):
            raise HTTPException(status_code=404, detail="Upload not found")

        metadata_path = self.root / upload_id / "metadata.json"

        if not metadata_path.is_file():
            raise HTTPException(status_code=404, detail="Upload not found")

        try:
            metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            raise HTTPException(status_code=404, detail="Upload not found")

        expected = metadata.get("token", "")

        if not hmac.compare_digest(str(expected), str(token)):
            raise HTTPException(status_code=404, detail="Upload not found")

        if time.time() >= metadata.get("expires_at", 0):
            self.delete(upload_id)
            raise HTTPException(status_code=404, detail="Upload expired")

        return metadata

    def delete(self, upload_id: str):
        shutil.rmtree(self.root / upload_id, ignore_errors=True)

    def cleanup_expired(self):
        now = time.time()

        for folder in self.root.iterdir():
            if not folder.is_dir():
                continue

            metadata_path = folder / "metadata.json"

            try:
                if metadata_path.exists():
                    metadata = json.loads(
                        metadata_path.read_text(encoding="utf-8")
                    )
                    expired = now >= metadata.get("expires_at", 0)
                else:
                    expired = now - folder.stat().st_mtime >= SESSION_SECONDS

                if expired:
                    shutil.rmtree(folder, ignore_errors=True)

            except (OSError, ValueError):
                continue


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()

    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)

    return digest.hexdigest()
