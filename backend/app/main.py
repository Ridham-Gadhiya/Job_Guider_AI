import threading
import uuid
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from starlette.middleware.base import BaseHTTPMiddleware

import app.models  # noqa: F401
from app.api.routes import admin, admin_analytics, auth_otp, jobs, resume, user
from app.core.config import settings
from app.core.errors import register_exception_handlers
from app.core.limiter import limiter
from app.db.database import Base, engine
from app.services.ingestion import start_periodic_ingestion

BASE_DIR = Path(__file__).resolve().parent
BACKEND_DIR = BASE_DIR.parent
FRONTEND_DIR = BACKEND_DIR.parent / "frontend"
STATIC_DIR = BASE_DIR / "static"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    if settings.AUTO_CREATE_TABLES:
        Base.metadata.create_all(bind=engine)
    stop_event = threading.Event()
    if settings.AUTO_FETCH_LIVE_JOBS:
        start_periodic_ingestion(
            interval_minutes=settings.LIVE_SYNC_INTERVAL_MINUTES,
            max_per_source=settings.LIVE_SYNC_MAX_PER_SOURCE,
            stop_event=stop_event,
        )
    try:
        yield
    finally:
        stop_event.set()


class RequestContextAndSecurityMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        request.state.request_id = request_id
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "img-src 'self' data: https:; "
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
            "font-src 'self' https://fonts.gstatic.com; "
            "script-src 'self'; "
            "connect-src 'self' http://127.0.0.1:8000 http://localhost:8000; "
            "frame-ancestors 'none';"
        )
        return response


def create_app() -> FastAPI:
    app = FastAPI(
        title="JobAI Search API",
        version="2.0.0",
        lifespan=lifespan,
        docs_url=None if settings.is_production else "/docs",
        redoc_url=None if settings.is_production else "/redoc",
        openapi_url=None if settings.is_production else "/openapi.json",
    )

    app.state.limiter = limiter
    register_exception_handlers(app)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.ALLOWED_ORIGINS,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
        expose_headers=["X-Request-ID"],
    )
    app.add_middleware(RequestContextAndSecurityMiddleware)

    # API Routers
    app.include_router(auth_otp.router, prefix="/auth", tags=["Auth OTP"])
    app.include_router(admin.router, prefix="/admin", tags=["Admin"])
    app.include_router(admin_analytics.router, tags=["Admin Analytics"])
    app.include_router(jobs.router, prefix="/jobs", tags=["Jobs"])
    app.include_router(user.router, prefix="/users", tags=["Users"])
    app.include_router(resume.router, prefix="/users", tags=["Resume"])

    # Generated job card images
    STATIC_DIR.mkdir(parents=True, exist_ok=True)
    (STATIC_DIR / "images").mkdir(parents=True, exist_ok=True)
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

    # Health check (verifies DB connectivity)
    @app.get("/api/health", tags=["Health"])
    def health_check():
        db_ok = True
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
        except Exception:
            db_ok = False
        return {
            "status": "ok" if db_ok else "degraded",
            "database": "connected" if db_ok else "unreachable",
            "version": "2.0.0",
        }

    # Optional single-service hosting of the built React SPA (../frontend/dist/)
    dist_dir = FRONTEND_DIR / "dist"
    assets_dir = dist_dir / "assets"
    if dist_dir.exists() and (dist_dir / "index.html").exists():
        if assets_dir.exists():
            app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="spa-assets")

        spa_index = str(dist_dir / "index.html")

        @app.get("/", include_in_schema=False)
        @app.get("/job", include_in_schema=False)
        @app.get("/login", include_in_schema=False)
        @app.get("/signup", include_in_schema=False)
        @app.get("/onboarding", include_in_schema=False)
        @app.get("/profile", include_in_schema=False)
        @app.get("/admin", include_in_schema=False)
        def serve_spa():
            return FileResponse(spa_index)

    return app


app = create_app()
