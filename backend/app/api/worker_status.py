from fastapi import APIRouter, Request

router = APIRouter(tags=["Worker Status"])


@router.get("/worker-status")
async def worker_status(request: Request):
    upload_busy = request.app.state.upload_lock.locked()
    review_busy = request.app.state.review_lock.locked()

    return {
        "status": "busy" if upload_busy or review_busy else "idle",
        "upload_worker_busy": upload_busy,
        "review_worker_busy": review_busy,
    }
