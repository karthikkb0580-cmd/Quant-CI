import asyncio
import time

from backend.app.uploads.storage import MAX_WORKSPACE_BYTES

from fastapi import APIRouter, Header, HTTPException, Request
from fastapi.responses import JSONResponse

from backend.app.uploads.security import (
    ArchiveSecurityError,
    extract_archive,
)
from backend.app.uploads.storage import (
    SESSION_SECONDS,
    UploadStore,
    sha256_file,
)


router = APIRouter(prefix="/uploads", tags=["Uploads"])


def get_store(request: Request) -> UploadStore:
    return request.app.state.upload_store


@router.post("", status_code=201)
async def upload_project(request: Request):
    settings = request.app.state.settings
    store = get_store(request)

    if request.app.state.upload_lock.locked():
        raise HTTPException(
            status_code=429,
            detail="Another upload is already processing",
        )

    async with request.app.state.upload_lock:
        return await _process_upload(request, settings, store)


async def _process_upload(request: Request, settings, store: UploadStore):
    await asyncio.to_thread(store.cleanup_expired)

    if await asyncio.to_thread(store.disk_usage) >= MAX_WORKSPACE_BYTES:
        raise HTTPException(
            status_code=507,
            detail="Temporary storage quota exceeded",
        )

    content_type = request.headers.get("content-type", "").split(";")[0].strip()

    if content_type not in {
        "application/zip",
        "application/octet-stream",
    }:
        raise HTTPException(
            status_code=415,
            detail="Only raw ZIP uploads are supported",
        )

    content_length = request.headers.get("content-length")

    if content_length is not None:
        try:
            declared_size = int(content_length)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid content length")

        if declared_size > settings.max_upload_bytes:
            raise HTTPException(status_code=413, detail="Upload exceeds size limit")

    upload_id, token, folder = store.create()

    archive_path = folder / "project.zip"
    destination = folder / "project"

    received = 0

    try:
        with archive_path.open("xb") as output:
            async for chunk in request.stream():
                received += len(chunk)

                if received > settings.max_upload_bytes:
                    raise HTTPException(
                        status_code=413,
                        detail="Upload exceeds size limit",
                    )

                if chunk:
                    if (
                        await asyncio.to_thread(store.disk_usage)
                        + len(chunk)
                        > MAX_WORKSPACE_BYTES
                    ):
                        raise HTTPException(
                            status_code=507,
                            detail="Temporary storage quota exceeded",
                        )

                    await asyncio.to_thread(output.write, chunk)

        if received == 0:
            raise HTTPException(status_code=400, detail="Empty upload")

        try:
            if (
                await asyncio.to_thread(store.disk_usage)
                + 1_000_000_000
                > MAX_WORKSPACE_BYTES
            ):
                raise HTTPException(
                    status_code=507,
                    detail="Insufficient temporary storage quota",
                )

            archive_info = await asyncio.to_thread(
                extract_archive,
                archive_path,
                destination,
            )
        except ArchiveSecurityError as exc:
            raise HTTPException(
                status_code=422,
                detail=str(exc),
            ) from exc

        checksum = await asyncio.to_thread(sha256_file, archive_path)

        metadata = {
            "upload_id": upload_id,
            "token": token,
            "created_at": time.time(),
            "expires_at": time.time() + SESSION_SECONDS,
            "archive_bytes": received,
            "sha256": checksum,
            "file_count": archive_info["file_count"],
            "expanded_bytes": archive_info["expanded_bytes"],
            "status": "quarantined",
        }

        store.save_metadata(upload_id, metadata)

        return {
            "upload_id": upload_id,
            "access_token": token,
            "status": "quarantined",
            "archive_bytes": received,
            "sha256": checksum,
            "file_count": archive_info["file_count"],
            "expanded_bytes": archive_info["expanded_bytes"],
            "expires_at": metadata["expires_at"],
        }

    except Exception:
        store.delete(upload_id)
        raise


@router.get("/{upload_id}")
def inspect_upload(
    request: Request,
    upload_id: str,
    x_upload_token: str = Header(default=""),
):
    metadata = get_store(request).get(upload_id, x_upload_token)

    return {
        key: value
        for key, value in metadata.items()
        if key != "token"
    }


@router.delete("/{upload_id}", status_code=204)
def delete_upload(
    request: Request,
    upload_id: str,
    x_upload_token: str = Header(default=""),
):
    store = get_store(request)
    store.get(upload_id, x_upload_token)
    store.delete(upload_id)
