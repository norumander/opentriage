"""FastAPI application factory for the OpenTriage API.

Entry point: uvicorn src.api.main:app --reload --port 8080
"""

from __future__ import annotations

import logging
import os
from contextlib import asynccontextmanager
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.middleware import add_middleware
from src.api.routes import router

load_dotenv(override=True)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncGenerator[None]:
    """Manage application lifecycle — clean up FHIR clients on shutdown."""
    yield
    # Shutdown: close any open FHIR clients
    try:
        from tools.registry import get_fhir_client

        client = get_fhir_client()
        if client is not None:
            await client.aclose()
            logger.info("FHIR client connection pool closed")
    except Exception:
        logger.debug("No FHIR client to close on shutdown")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    application = FastAPI(
        title="OpenTriage API",
        description="Clinical triage agent for OpenEMR",
        version="0.1.0",
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    # CORS — allow frontend dev server
    allowed_origins = os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")
    application.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type", "Authorization"],
    )

    # Custom middleware (logging, timing)
    add_middleware(application)

    # Routes
    application.include_router(router)

    @application.get("/health")
    async def health_check() -> dict[str, Any]:
        from src.api.health import check_health

        return await check_health()

    return application


app = create_app()
