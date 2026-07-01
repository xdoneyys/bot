"""
FastAPI backend.
Tanggung jawab:
1. Terima job dari bot Telegram (POST /jobs)
2. Jalankan recon secara async, simpan hasil ke DB
3. Sediakan endpoint buat dashboard (GET /reports, GET /reports/{id})
"""
import json
import asyncio
from datetime import datetime
from contextlib import asynccontextmanager

from fastapi import FastAPI, Depends, HTTPException, BackgroundTasks
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi import Request
from sqlalchemy.orm import Session
from pydantic import BaseModel

from backend.models.db import init_db, get_db, Client, Report, JobStatus, QueryType
from backend.modules.aggregator import run_recon


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="OSINT Recon API", lifespan=lifespan)
app.mount("/static", StaticFiles(directory="backend/dashboard/static"), name="static")
templates = Jinja2Templates(directory="backend/dashboard/templates")


class JobCreate(BaseModel):
    telegram_id: str
    telegram_username: str | None = None
    query_type: str  # email | phone | name | username
    query_value: str


def get_or_create_client(db: Session, telegram_id: str, telegram_username: str | None) -> Client:
    client = db.query(Client).filter(Client.telegram_id == telegram_id).first()
    if not client:
        client = Client(telegram_id=telegram_id, username=telegram_username)
        db.add(client)
        db.commit()
        db.refresh(client)
    return client


async def process_job(report_id: str):
    """Dijalankan di background: eksekusi recon lalu update DB."""
    from backend.models.db import SessionLocal
    db = SessionLocal()
    try:
        report = db.query(Report).filter(Report.id == report_id).first()
        if not report:
            return
        report.status = JobStatus.running
        db.commit()

        try:
            result = await run_recon(report.query_type.value, report.query_value)
            report.result_json = json.dumps(result, ensure_ascii=False)
            report.status = JobStatus.done
        except Exception as e:
            report.error_message = str(e)
            report.status = JobStatus.failed

        report.finished_at = datetime.utcnow()
        db.commit()
    finally:
        db.close()


@app.post("/jobs")
def create_job(job: JobCreate, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    if job.query_type not in [q.value for q in QueryType]:
        raise HTTPException(status_code=400, detail="query_type tidak valid")

    client = get_or_create_client(db, job.telegram_id, job.telegram_username)

    report = Report(
        client_id=client.id,
        query_type=QueryType(job.query_type),
        query_value=job.query_value,
        status=JobStatus.pending,
    )
    db.add(report)
    db.commit()
    db.refresh(report)

    background_tasks.add_task(process_job, report.id)

    return {"report_id": report.id, "status": report.status}


@app.get("/jobs/{report_id}")
def get_job(report_id: str, db: Session = Depends(get_db)):
    report = db.query(Report).filter(Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report tidak ditemukan")

    result = json.loads(report.result_json) if report.result_json else None
    return {
        "id": report.id,
        "status": report.status,
        "query_type": report.query_type,
        "query_value": report.query_value,
        "result": result,
        "error": report.error_message,
    }


# ---------- Dashboard routes (server-rendered) ----------

@app.get("/dashboard")
def dashboard_home(request: Request, db: Session = Depends(get_db)):
    reports = db.query(Report).order_by(Report.created_at.desc()).limit(100).all()
    return templates.TemplateResponse(
        "dashboard.html", {"request": request, "reports": reports}
    )


@app.get("/dashboard/report/{report_id}")
def dashboard_report_detail(request: Request, report_id: str, db: Session = Depends(get_db)):
    report = db.query(Report).filter(Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report tidak ditemukan")
    result = json.loads(report.result_json) if report.result_json else None
    return templates.TemplateResponse(
        "report_detail.html",
        {"request": request, "report": report, "result": result},
    )


@app.get("/health")
def health():
    return {"status": "ok"}
