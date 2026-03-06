from datetime import date

from pydantic import BaseModel


class AnnotationImpactOut(BaseModel):
    metric_name: str
    baseline_value: float
    post_value: float
    delta_pct: float
    p_value: float
    significant: bool


class AnnotationBatchOut(BaseModel):
    batch_id: str
    start_date: date
    end_date: date
    grouped_changes: list[dict]
    confidence: float
    summary: str
    recommendations: list[str]
    impacts: list[AnnotationImpactOut]
