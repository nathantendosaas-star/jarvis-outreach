"""Environment-backed configuration with safe defaults and no embedded secrets."""
from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path

from dotenv import load_dotenv


class ConfigError(ValueError):
    pass


def _bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    if value.lower() in {"1", "true", "yes"}:
        return True
    if value.lower() in {"0", "false", "no"}:
        return False
    raise ConfigError("Boolean configuration must be true or false")


@dataclass(frozen=True)
class Settings:
    bot_contact: str
    wave_size: int
    audit_concurrency: int
    places_enabled: bool
    places_monthly_cap: int
    sheet_id: str | None
    service_account_json: str | None
    gemini_api_key: str | None
    gemini_model_main: str | None
    gemini_model_lite: str | None
    pagespeed_api_key: str | None
    overpass_url: str
    overpass_alternate_urls: list[str]
    nominatim_url: str

    @classmethod
    def from_env(cls, *, require_runtime_secrets: bool = False) -> "Settings":
        load_dotenv()
        settings = cls(
            bot_contact=os.getenv("BOT_CONTACT", ""),
            wave_size=int(os.getenv("WAVE_SIZE", "15")),
            audit_concurrency=int(os.getenv("AUDIT_CONCURRENCY", "5")),
            places_enabled=_bool(os.getenv("PLACES_ENABLED")),
            places_monthly_cap=int(os.getenv("PLACES_MONTHLY_CAP", "300")),
            sheet_id=os.getenv("SHEET_ID") or None,
            service_account_json=os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON") or None,
            gemini_api_key=os.getenv("GEMINI_API_KEY") or None,
            gemini_model_main=os.getenv("GEMINI_MODEL_MAIN") or None,
            gemini_model_lite=os.getenv("GEMINI_MODEL_LITE") or None,
            pagespeed_api_key=os.getenv("PAGESPEED_API_KEY") or None,
            overpass_url=os.getenv("OVERPASS_URL", "https://overpass-api.de/api/interpreter"),
            overpass_alternate_urls=[url.strip() for url in os.getenv("OVERPASS_ALTERNATE_URLS", "").split(",") if url.strip()],
            nominatim_url=os.getenv("NOMINATIM_URL", "https://nominatim.openstreetmap.org/search"),
        )
        if settings.wave_size < 1 or settings.audit_concurrency < 1 or settings.places_monthly_cap < 0:
            raise ConfigError("Numeric limits must be non-negative, with positive wave and concurrency")
        if require_runtime_secrets:
            missing = [name for name, value in {
                "BOT_CONTACT": settings.bot_contact,
                "SHEET_ID": settings.sheet_id,
                "GOOGLE_SERVICE_ACCOUNT_JSON": settings.service_account_json,
                "GEMINI_API_KEY": settings.gemini_api_key,
                "GEMINI_MODEL_MAIN": settings.gemini_model_main,
                "GEMINI_MODEL_LITE": settings.gemini_model_lite,
            }.items() if not value]
            if missing:
                raise ConfigError("Missing required configuration: " + ", ".join(missing))
        return settings


ROOT = Path(__file__).resolve().parents[1]
