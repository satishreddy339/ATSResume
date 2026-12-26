"""FastAPI application entrypoint for ATSResume local-first platform."""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app import __version__
from app.api import ai, analysis, builder, jobs, privacy, resumes, sample
from app.config import get_settings
from app.db import get_db
from app.parsers.ocr_parser import is_tesseract_available
from app.security.cleanup import cleanup_expired_files
from app.security.redaction import install_redaction_filter

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
install_redaction_filter()
logger = logging.getLogger("atsresume")


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    settings.ensure_dirs()
    get_db().init_schema()
    deleted = cleanup_expired_files([settings.uploads_dir, settings.exports_dir], settings.temp_file_ttl_minutes)
    logger.info("ATSResume v%s started (local-first). Cleaned %d expired temp file(s).", __version__, deleted)
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version=__version__,
        description="Local-First AI Resume Analyzer & Universal ATS Resume Builder (Gemini-First, Zero-Fabrication)",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def add_security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        elif request.url.path.startswith("/assets/"):
            response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
        else:
            response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
        return response

    @app.exception_handler(Exception)
    async def unhandled_exc_handler(request: Request, exc: Exception):
        logger.exception("Unhandled error on %s", request.url.path)
        return JSONResponse(status_code=500, content={"detail": "Internal server error."})

    @app.get("/api/health", tags=["Health"])
    async def health_check():
        s = get_settings()
        return {
            "status": "ok",
            "version": __version__,
            "local_first": True,
            "ocr_available": is_tesseract_available(),
            "gemini_configured_via_env": bool(s.gemini_api_key),
            "auth_required": bool(s.local_auth_token),
        }

    app.include_router(resumes.router)
    app.include_router(jobs.router)
    app.include_router(analysis.router)
    app.include_router(ai.router)
    app.include_router(builder.router)
    app.include_router(privacy.router)
    app.include_router(sample.router)

    # Optionally serve built React frontend directly from FastAPI (:8000)
    dist_dir = settings.frontend_dist_dir
    if dist_dir.exists() and (dist_dir / "index.html").exists():
        assets = dist_dir / "assets"
        if assets.exists():
            app.mount("/assets", StaticFiles(directory=str(assets)), name="assets")

        @app.get("/{full_path:path}", include_in_schema=False)
        async def serve_spa(full_path: str):
            if full_path.startswith("api/"):
                return JSONResponse(status_code=404, content={"detail": "Not found"})
            candidate = dist_dir / full_path
            if full_path and candidate.exists() and candidate.is_file():
                return FileResponse(str(candidate))
            return FileResponse(str(dist_dir / "index.html"))

    return app


app = create_app()
