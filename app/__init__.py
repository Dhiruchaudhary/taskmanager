from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .database import init_store
from .routes.tasks import router as tasks_router


def create_app(data_file: str | None = None, cors_origins: list[str] | None = None) -> FastAPI:
    app = FastAPI(
        title="Task Manager API",
        description=(
            "A simple CRUD task manager REST API. "
            "Use the interactive docs below to explore all endpoints."
        ),
        version="1.0.0",
        docs_url="/docs",
        redoc_url="/redoc",
    )

    # ── Store ─────────────────────────────────────────────────────────────────
    init_store(data_file)

    # ── CORS ──────────────────────────────────────────────────────────────────
    origins = cors_origins or ["*"]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ── Global error handler ──────────────────────────────────────────────────
    @app.exception_handler(Exception)
    async def unhandled_exception(request: Request, exc: Exception):
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal server error", "type": type(exc).__name__},
        )

    # ── Routes ────────────────────────────────────────────────────────────────
    app.include_router(tasks_router, prefix="/api")

    @app.get("/health", tags=["health"], summary="Health check")
    def health():
        return {"status": "ok"}

    return app
