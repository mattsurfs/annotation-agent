from pydantic import BaseModel


class Settings(BaseModel):
    app_name: str = "GA4 Annotation Engine"
    database_url: str = "sqlite:///./data/annotation_engine.db"
    alpha: float = 0.05
    min_effect_roas_pct: float = 10.0
    grouping_window_hours: int = 48
    min_window_days: int = 7


settings = Settings()
