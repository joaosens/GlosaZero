from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[2]
SAMPLE_TISS_DIR = REPO_ROOT / "sample_tiss"
SCRIPTS_DIR = REPO_ROOT / "scripts"

DEFAULT_SECRET_KEY = "glosazero-dev-secret-key-64-chars-minimum-for-local-exec-2026"
DEFAULT_JWT_SECRET = "glosazero-dev-jwt-hmac-sha256-secret-key-2026"
DEFAULT_WEBHOOK_SECRET = "whsec_glosazero_pix_stripe_hmac_secret_2026"


def _build_origin_url(domain_or_url: str, default_host: str, env: str) -> str:
    raw = (domain_or_url or "").strip().rstrip("/")
    if not raw:
        raw = default_host
    lower = raw.lower()
    if lower.startswith("http://") or lower.startswith("https://"):
        return raw
    host_only = raw.split("/", 1)[0].split(":", 1)[0].lower()
    is_local = host_only in {"localhost", "127.0.0.1", ""}
    scheme = "http" if (env.strip().lower() == "development" or is_local) else "https"
    return f"{scheme}://{raw}"


class Settings(BaseSettings):
    """Application settings aligned with the Sens Labs environment contract."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Tipo de Execucao
    ENV: str = "development"
    DEBUG: bool = False

    # Dominios Publicos
    APP_DOMAIN: str = "localhost:3000"
    API_DOMAIN: str = "localhost:8000"
    ACME_EMAIL: str = "contato@senslabs.com.br"
    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"

    # Banco de Dados (PostgreSQL em producao / SQLite local fallback)
    POSTGRES_USER: str = "glosazero"
    POSTGRES_PASSWORD: str = ""
    POSTGRES_DB: str = "glosazero"
    DATABASE_URL: str = "sqlite:///./glosazero.db"

    # Seguranca & Autenticacao
    SECRET_KEY: str = DEFAULT_SECRET_KEY
    JWT_SECRET: str = DEFAULT_JWT_SECRET
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    JWT_EXP_SECONDS: int | None = None

    # Payments (Mercado Pago — opcionais enquanto nao acionados)
    MERCADOPAGO_ACCESS_TOKEN: str | None = None
    MERCADOPAGO_PUBLIC_KEY: str | None = None
    MERCADOPAGO_WEBHOOK_SECRET: str | None = None
    WEBHOOK_SECRET: str = DEFAULT_WEBHOOK_SECRET

    # E-mails automaticos transacionais (Brevo SMTP — opcionais enquanto nao acionados)
    SMTP_HOST: str = "smtp-relay.brevo.com"
    SMTP_PORT: int = 587
    SMTP_TLS: bool = True
    SMTP_USER: str | None = None
    SMTP_PASSWORD: str | None = None
    EMAIL_FROM_NAME: str = "Sens Labs"
    EMAIL_FROM: str = "contato@senslabs.com.br"

    # Regras de Negocio & Limites Especificos do GlosaZero
    CLINIC_NAME: str = "Clínica Médica & Diagnósticos São Lucas Ltda"
    CLINIC_CNES: str = "2078451"
    CLINIC_CNPJ: str = "12345678000195"
    AUTO_SEED_ON_STARTUP: bool = True
    PRO_PLAN_PRICE_CENTS: int = 49700
    PIX_KEY: str = "finops-saas@glosazero.com.br"
    PIX_MERCHANT_CITY: str = "SAO PAULO"
    UNDERPAYMENT_TOLERANCE_CENTS: int = 2
    SLA_URGENT_DAYS_THRESHOLD: int = 7
    SLA_CRITICAL_DAYS_THRESHOLD: int = 5
    SLA_WARNING_DAYS_THRESHOLD: int = 15
    MAX_UPLOAD_MB: int = 25

    @model_validator(mode="after")
    def _validate_and_sync_settings(self) -> "Settings":
        if not self.DATABASE_URL.strip():
            raise ValueError("DATABASE_URL não pode estar vazia.")
        if self.ACCESS_TOKEN_EXPIRE_MINUTES <= 0:
            raise ValueError("ACCESS_TOKEN_EXPIRE_MINUTES deve ser maior que zero.")
        if self.SMTP_PORT <= 0:
            raise ValueError("SMTP_PORT deve ser maior que zero.")
        if self.MAX_UPLOAD_MB <= 0:
            raise ValueError("MAX_UPLOAD_MB deve ser maior que zero.")
        if self.PRO_PLAN_PRICE_CENTS < 0:
            raise ValueError("PRO_PLAN_PRICE_CENTS não pode ser negativo.")
        if self.UNDERPAYMENT_TOLERANCE_CENTS < 0:
            raise ValueError("UNDERPAYMENT_TOLERANCE_CENTS não pode ser negativo.")
        if (
            self.SLA_CRITICAL_DAYS_THRESHOLD <= 0
            or self.SLA_URGENT_DAYS_THRESHOLD <= 0
            or self.SLA_WARNING_DAYS_THRESHOLD <= 0
        ):
            raise ValueError("Os limites de dias de SLA devem ser maiores que zero.")

        for opt_field in (
            "MERCADOPAGO_ACCESS_TOKEN",
            "MERCADOPAGO_PUBLIC_KEY",
            "MERCADOPAGO_WEBHOOK_SECRET",
            "SMTP_USER",
            "SMTP_PASSWORD",
        ):
            val = getattr(self, opt_field)
            if isinstance(val, str) and not val.strip():
                setattr(self, opt_field, None)

        mp_wh = (self.MERCADOPAGO_WEBHOOK_SECRET or "").strip()
        if mp_wh and self.WEBHOOK_SECRET == DEFAULT_WEBHOOK_SECRET:
            self.WEBHOOK_SECRET = mp_wh
        return self

    @property
    def is_production(self) -> bool:
        return self.ENV.strip().lower() == "production"

    @property
    def jwt_exp_seconds(self) -> int:
        if self.JWT_EXP_SECONDS is not None and self.JWT_EXP_SECONDS > 0:
            return self.JWT_EXP_SECONDS
        return self.ACCESS_TOKEN_EXPIRE_MINUTES * 60

    @property
    def frontend_url(self) -> str:
        return _build_origin_url(self.APP_DOMAIN, "localhost:3000", self.ENV)

    @property
    def backend_url(self) -> str:
        return _build_origin_url(self.API_DOMAIN, "localhost:8000", self.ENV)

    @property
    def cors_origins_list(self) -> list[str]:
        raw = self.CORS_ORIGINS.strip()
        origins: list[str] = []
        if raw.startswith("["):
            try:
                parsed = json.loads(raw)
                if isinstance(parsed, list):
                    origins = [
                        str(item).strip().rstrip("/")
                        for item in parsed
                        if str(item).strip()
                    ]
            except json.JSONDecodeError:
                origins = []
        if not origins and raw:
            origins = [
                origin.strip().rstrip("/")
                for origin in raw.split(",")
                if origin.strip()
            ]
        frontend = self.frontend_url.strip().rstrip("/")
        if frontend and frontend not in origins:
            origins.append(frontend)
        return origins


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
