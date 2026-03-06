from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.api.routes import router
from app.core.init_db import init_db
from app.scheduler import start_scheduler, stop_scheduler


app = FastAPI(title="GA4 Annotation Engine", version="0.1.0")
app.include_router(router)

base_dir = Path(__file__).parent
static_dir = base_dir / "static"
templates = Jinja2Templates(directory=str(static_dir / "templates"))
app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")


@app.on_event("startup")
def on_startup() -> None:
    init_db()
    start_scheduler()


@app.on_event("shutdown")
def on_shutdown() -> None:
    stop_scheduler()


@app.get("/", response_class=HTMLResponse)
def dashboard(request: Request):
    return templates.TemplateResponse("dashboard.html", {"request": request})
