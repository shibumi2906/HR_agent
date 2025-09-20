from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from app.api.routers import evaluate, health, admin
from app.config.settings import settings
import logging
import time

logger = logging.getLogger("app")


def create_app() -> FastAPI:
    # Configure logging level
    logging.basicConfig(level=getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO))

    app = FastAPI(title="Vacancy-Resume Evaluator")

    # CORS
    origins = [o.strip() for o in (settings.CORS_ORIGINS or "").split(",") if o.strip()] or ["*"]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"]
    )

    @app.middleware("http")
    async def log_requests(request: Request, call_next):
        start = time.time()
        response = None
        try:
            response = await call_next(request)
            return response
        finally:
            duration_ms = int((time.time() - start) * 1000)
            logger.info(
                "request",
                extra={
                    "method": request.method,
                    "path": request.url.path,
                    "status": getattr(response, "status_code", None),
                    "duration_ms": duration_ms,
                    "client": request.client.host if request.client else None,
                }
            )

    app.include_router(health.router)
    app.include_router(evaluate.router, prefix="/v1")
    app.include_router(admin.router)
    return app
