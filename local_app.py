"""All-in-one local server: dashboard + QR + check-in + report on ONE port (no Docker needed)."""
from pathlib import Path
from fastapi import FastAPI
from fastapi.responses import FileResponse

from services.qr.app import app as qr_app
from services.checkin.app import app as checkin_app
from services.report.app import app as report_app

INDEX = Path(__file__).parent / "services" / "web" / "index.html"

app = FastAPI(title="QR Attendance (local)")
app.mount("/api/qr", qr_app)
app.mount("/api/checkin", checkin_app)
app.mount("/api/report", report_app)


@app.get("/health")
def health():
    return {"status": "ok", "service": "local-all-in-one"}


@app.get("/")
def index():
    return FileResponse(INDEX)
