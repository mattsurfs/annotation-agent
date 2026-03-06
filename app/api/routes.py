from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import AnnotationBatch, AnnotationImpact, GA4Timeseries, SyncRun
from app.services import run_sync_and_analysis

router = APIRouter(prefix="/api", tags=["api"])


@router.get("/health")
def health() -> dict:
    return {"status": "ok"}


@router.post("/sync/run")
def trigger_sync(source: str = Query(default="mock"), db: Session = Depends(get_db)) -> dict:
    return run_sync_and_analysis(db=db, source=source)


@router.get("/annotations")
def list_annotations(limit: int = 20, db: Session = Depends(get_db)) -> list[dict]:
    batches = (
        db.query(AnnotationBatch)
        .order_by(AnnotationBatch.start_date.desc())
        .limit(limit)
        .all()
    )
    payload = []
    for batch in batches:
        impacts = db.query(AnnotationImpact).filter(AnnotationImpact.batch_id == batch.batch_id).all()
        payload.append(
            {
                "batch_id": batch.batch_id,
                "start_date": str(batch.start_date),
                "end_date": str(batch.end_date),
                "grouped_changes": batch.grouped_changes,
                "confidence": batch.confidence,
                "summary": batch.summary,
                "recommendations": batch.recommendations,
                "impacts": [
                    {
                        "metric_name": i.metric_name,
                        "baseline_value": i.baseline_value,
                        "post_value": i.post_value,
                        "delta_pct": i.delta_pct,
                        "p_value": i.p_value,
                        "significant": i.significant,
                    }
                    for i in impacts
                ],
            }
        )
    return payload


@router.get("/timeseries")
def timeseries(db: Session = Depends(get_db)) -> list[dict]:
    rows = db.query(GA4Timeseries).order_by(GA4Timeseries.date.asc()).all()
    return [
        {
            "date": str(r.date),
            "scope_level": r.scope_level,
            "scope_id": r.scope_id,
            "revenue": r.revenue,
            "spend": r.spend,
            "cpc": r.cpc,
            "ctr": r.ctr,
            "cpa": r.cpa,
            "conv_rate": r.conv_rate,
            "roas": r.roas,
        }
        for r in rows
    ]


@router.get("/sync-runs")
def sync_runs(db: Session = Depends(get_db)) -> list[dict]:
    rows = db.query(SyncRun).order_by(SyncRun.started_at.desc()).limit(20).all()
    return [
        {
            "id": r.id,
            "source": r.source,
            "started_at": r.started_at.isoformat(),
            "completed_at": r.completed_at.isoformat() if r.completed_at else None,
            "status": r.status,
            "rows_ingested": r.rows_ingested,
            "errors": r.errors,
        }
        for r in rows
    ]
