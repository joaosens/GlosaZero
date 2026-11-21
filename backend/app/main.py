from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlmodel import Session

from app.api.routes_appeals import router as appeals_router
from app.api.routes_auth_billing import router as auth_billing_router
from app.api.routes_glosas import router as glosas_router
from app.api.routes_insurers import router as insurers_router
from app.api.routes_tiss_upload import router as tiss_upload_router
from app.config import (
    DEFAULT_JWT_SECRET,
    DEFAULT_SECRET_KEY,
    get_settings,
)
from app.db import create_db_and_tables, get_engine, get_session
from app.modules.saas_auth import TenantContext, get_tenant_context
from app.schemas.api import HealthResponse, SeedResponse
from app.seed import seed_demo_data

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    if settings.is_production:
        if settings.SECRET_KEY == DEFAULT_SECRET_KEY or settings.JWT_SECRET == DEFAULT_JWT_SECRET:
            logger.warning(
                "SECRET_KEY ou JWT_SECRET esta usando valor padrao em producao. "
                "Defina chaves exclusivas no .env.prod."
            )
        if not (settings.MERCADOPAGO_WEBHOOK_SECRET or "").strip():
            logger.warning(
                "MERCADOPAGO_WEBHOOK_SECRET nao configurado; webhooks usarao WEBHOOK_SECRET."
            )
        if not (settings.SMTP_USER and settings.SMTP_PASSWORD):
            logger.info(
                "SMTP_USER/SMTP_PASSWORD nao configurados; disparo transacional de e-mails desativado."
            )
    engine = get_engine()
    create_db_and_tables(engine)
    if settings.AUTO_SEED_ON_STARTUP:
        with Session(engine) as session:
            seed_demo_data(session, force=False, tenant_id="default")
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    application = FastAPI(
        title="GlosaZero API",
        description="Deterministic TISS v3.05/v4.01 Medical Billing Auditor, ANS Notice & Appeal Generator",
        version="0.2.0",
        debug=settings.DEBUG,
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["Content-Disposition"],
    )

    @application.get("/api/health", response_model=HealthResponse, tags=["System"])
    def health_check() -> HealthResponse:
        return HealthResponse(status="ok")

    @application.post("/api/demo/seed", response_model=SeedResponse, tags=["Demo"])
    def run_demo_seed(
        ctx: TenantContext = Depends(get_tenant_context),
        session: Session = Depends(get_session),
    ) -> SeedResponse:
        result = seed_demo_data(session, force=True, tenant_id=ctx.tenant_id)
        return SeedResponse(
            seeded=bool(result["seeded"]),
            insurers_count=int(result["insurers_count"]),
            tuss_rules_count=int(result["tuss_rules_count"]),
            glosas_open_count=int(result["glosas_open_count"]),
            total_open_glosa_cents=int(result["total_open_glosa_cents"]),
        )

    # Register glosas_router before insurers_router so /api/insurers/ranking resolves cleanly
    application.include_router(auth_billing_router)
    application.include_router(glosas_router)
    application.include_router(insurers_router)
    application.include_router(tiss_upload_router)
    application.include_router(appeals_router)

    return application


app = create_app()
