import asyncio
import csv

from fastapi import APIRouter, HTTPException, Request

from backend.app.history.preview import preview_history

router = APIRouter(prefix="/history", tags=["History"])
MAX_CSV_BYTES = 10_000_000


@router.post("/preview-csv")
async def preview_csv(request: Request):
    content_type = request.headers.get("content-type", "").split(";")[0].strip()
    if content_type not in {"text/csv", "application/csv"}:
        raise HTTPException(
            status_code=415, detail="Send a UTF-8 CSV file with Content-Type text/csv"
        )
    content = bytearray()
    try:
        async with asyncio.timeout(30):
            async for chunk in request.stream():
                if len(content) + len(chunk) > MAX_CSV_BYTES:
                    raise HTTPException(
                        status_code=413, detail="CSV exceeds the 10 MB preview limit"
                    )
                content.extend(chunk)
    except TimeoutError:
        raise HTTPException(status_code=408, detail="CSV upload timed out") from None
    try:
        return await asyncio.to_thread(preview_history, content)
    except UnicodeDecodeError:
        raise HTTPException(
            status_code=422, detail="CSV must use UTF-8 encoding"
        ) from None
    except csv.Error:
        raise HTTPException(status_code=422, detail="Malformed CSV data") from None
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None
