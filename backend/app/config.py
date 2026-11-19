from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[2]
SAMPLE_TISS_DIR = REPO_ROOT / "sample_tiss"
SCRIPTS_DIR = REPO_ROOT / "scripts"


class Settings(BaseSettings):
    """Application settings loaded from environment or defaults."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    DATABASE_URL: str = "sqlite:///./glosazero.db"
    CLINIC_NAME: str = "Clínica Médica & Diagnósticos São Lucas Ltda"
    CLINIC_CNES: str = "2078451"
    CLINIC_CNPJ: str = "12345678000195"
    AUTO_SEED_ON_STARTUP: bool = True
    CORS_ORIGINS: list[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]
    JWT_SECRET: str = "glosazero-dev-jwt-hmac-sha256-secret-key-2026"
    JWT_EXP_SECONDS: int = 86400
    WEBHOOK_SECRET: str = "whsec_glosazero_pix_stripe_hmac_secret_2026"
    PRO_PLAN_PRICE_CENTS: int = 49700


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
