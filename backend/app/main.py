from backend.app.api.optimization import router as optimization_router
import asyncio
from contextlib import asynccontextmanager
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from backend.app.api.intelligence import router as intelligence_router
from backend.app.api.static_analysis import router as static_analysis_router
from backend.app.api.test_discovery import router as test_discovery_router
from backend.app.api.test_impact import router as test_impact_router
from backend.app.api.evaluation import router as evaluation_router
from backend.app.api.uploads import router as uploads_router
from backend.app.api.health import router as health_router
from backend.app.core.config import Settings, get_settings


async def cleanup_worker(store):
    while True:
        await asyncio.sleep(300)
        await asyncio.to_thread(store.cleanup_expired)


def create_app(settings: Settings | None = None) -> FastAPI:
    configuration = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        task = asyncio.create_task(
            cleanup_worker(app.state.upload_store)
        )

        try:
            yield
        finally:
            task.cancel()

            try:
                await task
            except asyncio.CancelledError:
                pass

    app = FastAPI(
        lifespan=lifespan,
        title=configuration.app_name,
        version=configuration.app_version,
        docs_url="/docs" if configuration.environment != "production" else None,
        redoc_url=None,
        openapi_url=(
            "/openapi.json"
            if configuration.environment != "production"
            else None
        ),
    )

    app.state.settings = configuration
    app.state.upload_lock = asyncio.Lock()

    from backend.app.uploads.storage import UploadStore
    app.state.upload_store = UploadStore()

    @app.middleware("http")
    async def request_id_middleware(request: Request, call_next):
        request_id = uuid4().hex

        response = await call_next(request)

        response.headers["X-Request-ID"] = request_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Cache-Control"] = "no-store"

        return response

    @app.exception_handler(ValueError)
    async def value_error_handler(request: Request, exc: ValueError):
        return JSONResponse(
            status_code=400,
            content={"detail": "Invalid request data"},
        )

    app.include_router(
        health_router,
        prefix="/api/v1",
    )

    app.include_router(uploads_router, prefix="/api/v1")
    app.include_router(intelligence_router, prefix="/api/v1")
    app.include_router(static_analysis_router, prefix="/api/v1")
    app.include_router(test_discovery_router, prefix="/api/v1")
    app.include_router(test_impact_router, prefix="/api/v1")
    app.include_router(evaluation_router, prefix="/api/v1")

    return app


app = create_app()

app.include_router(optimization_router)
