import asyncio
import re
import time
from typing import Annotated

from fastapi import APIRouter, Header, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field

from backend.app.intelligence.project_review import review_project
from backend.app.uploads.security import ArchiveSecurityError, validate_member_name
from backend.app.uploads.storage import MAX_WORKSPACE_BYTES, SESSION_SECONDS

router = APIRouter(prefix="/intelligence", tags=["Project Review"])


class ReviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    budget_seconds: float = Field(default=60, ge=0, le=604800)
    estimates: dict[
        str, Annotated[float, Field(gt=0, le=604800, allow_inf_nan=False)]
    ] = Field(default_factory=dict, max_length=5000)


@router.post("/uploads/{upload_id}/review")
async def review_upload(
    request: Request,
    upload_id: str,
    payload: ReviewRequest,
    x_upload_token: str = Header(default=""),
):
    store = request.app.state.upload_store
    store.get(upload_id, x_upload_token)
    async with request.app.state.review_lock:
        store.get(upload_id, x_upload_token)
        try:
            return await asyncio.to_thread(
                review_project,
                store.root / upload_id / "project",
                payload.budget_seconds,
                payload.estimates,
            )
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/source-file", status_code=201)
async def upload_source(request: Request, x_filename: str = Header(default="")):
    if not re.fullmatch(
        r"[A-Za-z0-9][A-Za-z0-9_. -]{0,119}\.(py|ipynb)",
        x_filename,
        flags=re.IGNORECASE,
    ):
        raise HTTPException(
            status_code=422,
            detail="Choose a Python (.py) or notebook (.ipynb) file with a simple filename, or upload a project ZIP",
        )
    try:
        validate_member_name(x_filename)
    except ArchiveSecurityError as exc:
        raise HTTPException(
            status_code=422, detail="Choose a portable source filename"
        ) from exc
    if request.app.state.upload_lock.locked():
        raise HTTPException(
            status_code=429, detail="Another import or upload is processing"
        )
    async with request.app.state.upload_lock:
        content = bytearray()
        try:
            async with asyncio.timeout(30):
                async for chunk in request.stream():
                    if len(content) + len(chunk) > 2_000_000:
                        raise HTTPException(
                            status_code=413,
                            detail="Single source files must be 2 MB or smaller",
                        )
                    content.extend(chunk)
        except TimeoutError:
            raise HTTPException(
                status_code=408, detail="Source upload timed out"
            ) from None
        if not content:
            raise HTTPException(status_code=422, detail="Source file is empty")
        store = request.app.state.upload_store
        await asyncio.to_thread(store.cleanup_expired)
        if (
            await asyncio.to_thread(store.disk_usage) + len(content)
            > MAX_WORKSPACE_BYTES
        ):
            raise HTTPException(
                status_code=507, detail="Temporary storage quota exceeded"
            )
        upload_id, token, folder = store.create()
        try:
            project = folder / "project"
            project.mkdir()
            await asyncio.to_thread((project / x_filename).write_bytes, content)
            store.save_metadata(
                upload_id,
                {
                    "upload_id": upload_id,
                    "token": token,
                    "created_at": time.time(),
                    "expires_at": time.time() + SESSION_SECONDS,
                    "status": "quarantined",
                    "source": "file",
                },
            )
        except Exception:
            store.delete(upload_id)
            raise
        return {"upload_id": upload_id, "access_token": token, "status": "quarantined"}
