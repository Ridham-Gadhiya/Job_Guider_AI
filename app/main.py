import os
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from starlette.middleware.base import BaseHTTPMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.core.config import settings
from app.core.limiter import limiter
from app.db.database import Base, engine
import app.models  # noqa: F401 — ensures all models are registered before create_all

# ─── Create DB tables ────────────────────────────────────────────────────────
if settings.AUTO_CREATE_TABLES:
    Base.metadata.create_all(bind=engine)

# ─── App factory ─────────────────────────────────────────────────────────────
if settings.is_production:
    app = FastAPI(
        title="Job AI Search API",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )
else:
    app = FastAPI(
        title="Job AI Search API",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
    )

# ─── Rate limiter ─────────────────────────────────────────────────────────────
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# ─── CORS ─────────────────────────────────────────────────────────────────────
allowed_origins = [
    "https://job-ai-admin-panel.onrender.com",
    "https://job-guider-ai.onrender.com",
    "http://127.0.0.1:8000",
    "http://localhost:8000",
    "http://127.0.0.1:5500",
    "http://localhost:5500",
    "http://127.0.0.1:3000",
]

# Add production domains when deploying:
# allowed_origins += [
#     "https://yourdomain.com",
#     "https://www.yourdomain.com",
# ]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

# ─── Security headers ─────────────────────────────────────────────────────────
class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return response

app.add_middleware(SecurityHeadersMiddleware)

# ─── Routers ──────────────────────────────────────────────────────────────────
from app.api.routes import admin, jobs, user, admin_analytics  # noqa: E402

app.include_router(admin.router, prefix="/admin", tags=["Admin"])
app.include_router(jobs.router, prefix="/jobs", tags=["Jobs"])
app.include_router(user.router, prefix="/users", tags=["Users"])
app.include_router(admin_analytics.router, tags=["Admin Analytics"])

# ─── Static files ─────────────────────────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
app.mount("/static", StaticFiles(directory=os.path.join(BASE_DIR, "static")), name="static")

# ─── Page routes ──────────────────────────────────────────────────────────────
@app.get("/api/health")
def health_check():
    return {"message": "Job AI Search Backend Running 🚀"}

@app.get("/")
def user_page():
    return FileResponse(os.path.join(BASE_DIR, "static", "user", "index.html"))

@app.get("/job")
def job_page():
    return FileResponse(os.path.join(BASE_DIR, "static", "user", "job.html"))

@app.get("/login")
def login_page():
    return FileResponse(os.path.join(BASE_DIR, "static", "user", "login.html"))

@app.get("/signup")
def signup_page():
    return FileResponse(os.path.join(BASE_DIR, "static", "user", "signup.html"))

@app.get("/profile")
def profile_page():
    return FileResponse(os.path.join(BASE_DIR, "static", "user", "profile.html"))
