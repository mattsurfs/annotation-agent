from apscheduler.schedulers.background import BackgroundScheduler

from app.core.database import SessionLocal
from app.services import run_sync_and_analysis


scheduler = BackgroundScheduler(timezone="America/Los_Angeles")


def _scheduled_job() -> None:
    db = SessionLocal()
    try:
        run_sync_and_analysis(db, source="mock")
    finally:
        db.close()


def start_scheduler() -> None:
    if scheduler.running:
        return
    scheduler.add_job(_scheduled_job, "cron", hour="6,18", minute=0, id="twice_daily_sync", replace_existing=True)
    scheduler.start()


def stop_scheduler() -> None:
    if scheduler.running:
        scheduler.shutdown(wait=False)
