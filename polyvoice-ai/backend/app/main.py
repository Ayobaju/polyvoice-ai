"""
PolyVoice AI backend entrypoint.

Wires together: CORS, rate limiting, routers, DB table creation on
startup (dev convenience — use Alembic migrations in real production),
and a health check for uptime monitors / load balancers.
"""
import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

from app.core.config import get_settings
from app.db.session import Base, engine
from app.api.routes import auth, transcribe, translate, export, ai

settings = get_settings()

logging.basicConfig(
    level=logging.INFO if not settings.DEBUG else logging.DEBUG,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("polyvoice")

limiter = Limiter(key_func=get_remote_address, default_limits=[settings.RATE_LIMIT])

app = FastAPI(
    title=settings.APP_NAME,
    description="Multilingual speech transcription and translation API",
    version="1.0.0",
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def audit_log_middleware(request: Request, call_next):
    """Minimal audit logging: method, path, status, and caller IP."""
    response = await call_next(request)
    logger.info(
        "%s %s -> %s [%s]",
        request.method,
        request.url.path,
        response.status_code,
        get_remote_address(request),
    )
    return response


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


@app.on_event("startup")
def on_startup():
    # Dev convenience only. In staging/production, run:
    #   alembic upgrade head
    # instead of relying on create_all.
    if settings.ENVIRONMENT == "development":
        Base.metadata.create_all(bind=engine)


@app.get("/health", tags=["system"])
def health_check():
    return {"status": "ok", "app": settings.APP_NAME, "environment": settings.ENVIRONMENT}


app.include_router(auth.router)
app.include_router(transcribe.router)
app.include_router(translate.router)
app.include_router(export.router)
app.include_router(ai.router)
