import os
from typing import Optional

from pydantic import BaseModel


def _get_int(name: str, default: int) -> int:
    val = os.getenv(name)
    return int(val) if val is not None else default


def _get_float(name: str, default: float) -> float:
    val = os.getenv(name)
    return float(val) if val is not None else default


class Settings(BaseModel):
    app_name: str = os.getenv("APP_NAME", "GA4 Annotation Engine")
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./data/annotation_engine.db")

    alpha: float = _get_float("ALPHA", 0.05)
    min_effect_roas_pct: float = _get_float("MIN_EFFECT_ROAS_PCT", 10.0)
    grouping_window_hours: int = _get_int("GROUPING_WINDOW_HOURS", 48)
    min_window_days: int = _get_int("MIN_WINDOW_DAYS", 7)
    annotation_min_clicks: int = _get_int("ANNOTATION_MIN_CLICKS", 150)
    annotation_min_conversions: int = _get_int("ANNOTATION_MIN_CONVERSIONS", 10)
    annotation_max_baseline_cv: float = _get_float("ANNOTATION_MAX_BASELINE_CV", 0.5)

    ingest_retries: int = _get_int("INGEST_RETRIES", 3)
    ingest_retry_backoff_seconds: float = _get_float("INGEST_RETRY_BACKOFF_SECONDS", 0.5)

    ga4_property_id: Optional[str] = os.getenv("GA4_PROPERTY_ID")
    google_application_credentials: Optional[str] = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")

    google_ads_customer_id: Optional[str] = os.getenv("GOOGLE_ADS_CUSTOMER_ID")
    google_ads_developer_token: Optional[str] = os.getenv("GOOGLE_ADS_DEVELOPER_TOKEN")
    google_ads_login_customer_id: Optional[str] = os.getenv("GOOGLE_ADS_LOGIN_CUSTOMER_ID")
    google_ads_client_id: Optional[str] = os.getenv("GOOGLE_ADS_CLIENT_ID")
    google_ads_client_secret: Optional[str] = os.getenv("GOOGLE_ADS_CLIENT_SECRET")
    google_ads_refresh_token: Optional[str] = os.getenv("GOOGLE_ADS_REFRESH_TOKEN")


settings = Settings()
