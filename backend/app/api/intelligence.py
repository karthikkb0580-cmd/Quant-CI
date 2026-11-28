import asyncio
import time

from fastapi import APIRouter, Header, HTTPException, Request
from pydantic import BaseModel, Field

from backend.app.intelligence.detector import analyze_project
from backend.app.intelligence.github import (
    GitHubImportError,
    clone_public_repository,
)
from backend.app.uploads.storage import SESSION_SECONDS


router = APIRouter(prefix="/intelligence", tags=["Project Intelligence"])


class GitHubImportRequest(BaseModel):
    url: str = Field(min_length=1, max_length=300)


@router.get("/uploads/{upload_id}")
async def analyze_uploaded_project(
    request: Request,
    upload_id: str,
    x_upload_token: str = Header(default=""),
):
    store = request.app.state.upload_store
    store.get(upload_id, x_upload_token)

    project_path = store.root / upload_id / "project"

    try:
        return await asyncio.to_thread(analyze_project, project_path)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/github", status_code=201)
async def import_github_project(
    request: Request,
    payload: GitHubImportRequest,
):
    store = request.app.state.upload_store

    if request.app.state.upload_lock.locked():
        raise HTTPException(
            status_code=429,
            detail="Another import or upload is processing",
        )

    async with request.app.state.upload_lock:
        upload_id, token, folder = store.create()

        destination = folder / "project"

        try:
            repository = await asyncio.to_thread(
                clone_public_repository,
                payload.url,
                destination,
            )

            analysis = await asyncio.to_thread(
                analyze_project,
                destination,
            )

            metadata = {
                "upload_id": upload_id,
                "token": token,
                "created_at": time.time(),
                "expires_at": time.time() + SESSION_SECONDS,
                "status": "quarantined",
                "source": "github",
                **repository,
            }

            store.save_metadata(upload_id, metadata)

            return {
                "upload_id": upload_id,
                "access_token": token,
                "status": "quarantined",
                "repository": repository,
                "analysis": analysis,
            }

        except GitHubImportError as exc:
            store.delete(upload_id)
            raise HTTPException(
                status_code=422,
                detail=str(exc),
            ) from exc

        except Exception:
            store.delete(upload_id)
            raise
