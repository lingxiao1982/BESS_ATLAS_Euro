"""FastAPI 应用入口与工厂。

统一错误封装（{error:{code,message,details}}）、CORS、OpenAPI、启动建表与 seed。
"""

from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from .common import ApiError
from .config import get_settings
from .db_migrate import run_migrations
from .database import SessionLocal
from .routers import (
    admin,
    auth_user,
    countries,
    grid_assets,
    health,
    pipeline,
    prices,
    reports,
    revenue,
    scoring,
    sites,
)

logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    """构造并配置 FastAPI 应用。"""
    settings = get_settings()
    app = FastAPI(
        title="BESSAtlas Europe API",
        version=settings.version,
        description="REST API for BESSAtlas Europe — 独立储能选址平台后端",
        docs_url="/docs",
        openapi_url="/openapi.json",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.cors_origins),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    _register_exception_handlers(app)

    prefix = settings.api_prefix
    for module in (
        health,
        auth_user,
        countries,
        prices,
        sites,
        grid_assets,
        scoring,
        revenue,
        pipeline,
        reports,
        admin,
    ):
        app.include_router(module.router, prefix=prefix)

    @app.on_event("startup")
    def _on_startup() -> None:  # pragma: no cover - 由集成测试间接覆盖
        run_migrations()
        if settings.auto_seed:
            from .services.seed import seed_all

            db = SessionLocal()
            try:
                seed_all(db)
            finally:
                db.close()

    return app


def _register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(ApiError)
    async def _api_error(_: Request, exc: ApiError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {
                    "code": exc.code,
                    "message": exc.message,
                    "details": exc.details,
                }
            },
        )

    @app.exception_handler(StarletteHTTPException)
    async def _http_error(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {
                    "code": "HTTP_ERROR",
                    "message": str(exc.detail),
                    "details": {},
                }
            },
        )

    @app.exception_handler(RequestValidationError)
    async def _validation_error(
        _: Request, exc: RequestValidationError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={
                "error": {
                    "code": "VALIDATION_ERROR",
                    "message": "Request validation failed",
                    "details": {"errors": exc.errors()},
                }
            },
        )


app = create_app()
