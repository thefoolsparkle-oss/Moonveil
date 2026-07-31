from __future__ import annotations

import time
import uuid
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.exc import IntegrityError

from app.api.routes import router
from app.application.services import ConflictError, JobRunner, NotFoundError, seed_catalog
from app.domain.rules import DomainRuleError
from app.domain.providers.contracts import ProviderError
from app.infrastructure.database import ROOT, SessionLocal, get_session
from app.infrastructure.observability import configure_logging, log_event
from app.infrastructure.storage import LocalStorageAdapter
from app.infrastructure.media.probe import MediaProbe
from app.application.exporting import ExportRunner, FFmpegExporter
from app.infrastructure.secrets.stores import secret_store_from_environment


def error_response(request: Request, status_code: int, code: str, message: str, details: dict | None = None) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"error": {"code": code, "message": message, "details": details or {}, "request_id": getattr(request.state, "request_id", "unknown")}},
    )


def create_app(session_factory=SessionLocal, storage_root=None, *, secret_store=None, media_probe=None) -> FastAPI:
    storage = LocalStorageAdapter(storage_root or ROOT / "data" / "media")

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        with session_factory() as session:
            seed_catalog(session)
        app.state.runner.recover()
        yield

    app = FastAPI(title="Moonveil Core API", version="0.1.0", lifespan=lifespan)
    app.state.storage = storage
    app.state.secret_store = secret_store or secret_store_from_environment()
    app.state.media_probe = media_probe or MediaProbe()
    app.state.real_providers_enabled = os.getenv("MOONVEIL_ENABLE_REAL_PROVIDERS", "false").lower() == "true"
    app.state.confirmation_key = os.getenv("MOONVEIL_CONFIRMATION_SIGNING_KEY", uuid.uuid4().hex)
    app.state.runner = JobRunner(session_factory, storage, secret_store=app.state.secret_store, real_providers_enabled=app.state.real_providers_enabled, media_probe=app.state.media_probe)
    app.state.export_runner = ExportRunner(session_factory, FFmpegExporter(storage, app.state.media_probe))

    def scoped_session():
        session = session_factory()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_session] = scoped_session
    app.include_router(router)
    app.mount("/media", StaticFiles(directory=storage.root), name="media")
    frontend_dist = Path(__file__).resolve().parents[2] / "frontend" / "dist"
    if frontend_dist.is_dir():
        @app.get("/", include_in_schema=False)
        def frontend_redirect():
            return RedirectResponse("/ui/")

        app.mount("/ui", StaticFiles(directory=frontend_dist, html=True), name="frontend")

    @app.middleware("http")
    async def request_logging(request: Request, call_next):
        content_length = request.headers.get("content-length")
        if content_length and int(content_length) > 12 * 1024 * 1024:
            return error_response(request, 413, "REQUEST_TOO_LARGE", "request exceeds the 12 MiB server limit")
        request.state.request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        started = time.perf_counter()
        response = await call_next(request)
        response.headers["X-Request-ID"] = request.state.request_id
        log_event(
            "http_request",
            request_id=request.state.request_id,
            status=response.status_code,
            elapsed_ms=round((time.perf_counter() - started) * 1000, 2),
            path=request.url.path,
        )
        return response

    @app.exception_handler(NotFoundError)
    async def not_found(request: Request, exc: NotFoundError):
        return error_response(request, 404, "NOT_FOUND", str(exc))

    @app.exception_handler(ConflictError)
    async def conflict(request: Request, exc: ConflictError):
        return error_response(request, 409, "CONFLICT", str(exc))

    @app.exception_handler(DomainRuleError)
    async def business_rule(request: Request, exc: DomainRuleError):
        return error_response(request, 400, "BUSINESS_RULE", str(exc))

    @app.exception_handler(ProviderError)
    async def provider_failure(request: Request, exc: ProviderError):
        return error_response(request, 503 if exc.retryable else 400, exc.code.upper(), str(exc))

    @app.exception_handler(ValueError)
    async def invalid_value(request: Request, exc: ValueError):
        return error_response(request, 400, "BUSINESS_RULE", str(exc))

    @app.exception_handler(RequestValidationError)
    async def validation(request: Request, exc: RequestValidationError):
        return error_response(request, 422, "VALIDATION_ERROR", "request validation failed", {"errors": exc.errors()})

    @app.exception_handler(IntegrityError)
    async def integrity_error(request: Request, _exc: IntegrityError):
        return error_response(request, 409, "CONFLICT", "database constraint conflict")

    @app.exception_handler(Exception)
    async def unexpected_error(request: Request, exc: Exception):
        log_event("unexpected_error", request_id=getattr(request.state, "request_id", "unknown"), status="failed", error_code="INTERNAL_ERROR", error_type=type(exc).__name__)
        return error_response(request, 500, "INTERNAL_ERROR", "unexpected server error")

    return app


configure_logging()
app = create_app()
