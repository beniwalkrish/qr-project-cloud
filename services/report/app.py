import os
import io
import csv
from datetime import datetime, timezone
from fastapi import FastAPI, Depends, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine, Column, Integer, String, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.orm import declarative_base, sessionmaker, Session

DB_URL = os.getenv(
    "DATABASE_URL",
    f"postgresql://{os.getenv('POSTGRES_USER', 'qr_user')}:{os.getenv('POSTGRES_PASSWORD', 'qr_password')}@"
    f"{os.getenv('POSTGRES_HOST', 'db')}:{os.getenv('POSTGRES_PORT', '5432')}/{os.getenv('POSTGRES_DB', 'qr_attendance')}",
)
if DB_URL.startswith("sqlite"):
    engine = create_engine(DB_URL, connect_args={"check_same_thread": False})
else:
    engine = create_engine(DB_URL, pool_pre_ping=True, pool_recycle=300)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class Event(Base):
    __tablename__ = "events"
    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(64), unique=True, index=True, nullable=False)
    name = Column(String(160), nullable=False)
    course = Column(String(100), nullable=False)
    expected_students = Column(Integer, default=60, nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)


class Attendance(Base):
    __tablename__ = "attendances"
    __table_args__ = (UniqueConstraint("event_id", "roll_number", name="uq_event_roll"),)
    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(Integer, ForeignKey("events.id", ondelete="CASCADE"), nullable=False)
    roll_number = Column(String(50), nullable=False, index=True)
    student_name = Column(String(120), nullable=False)
    checked_in_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)


import time as _time
for _attempt in range(15):
    try:
        Base.metadata.create_all(bind=engine)
        break
    except Exception as _exc:  # DB not ready, or another service is creating tables
        print(f"[startup] create_all retry {_attempt + 1}/15: {_exc.__class__.__name__}")
        _time.sleep(2)
else:
    raise RuntimeError("Database not reachable after retries")


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


app = FastAPI(title="Reporting Service", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


@app.get("/health")
def health():
    return {"status": "ok", "service": "report"}


@app.get("/reports/{code}")
def get_report(code: str, db: Session = Depends(get_db)):
    ev = db.query(Event).filter(Event.code == code).first()
    if not ev:
        raise HTTPException(status_code=404, detail="Event not found")
    rows = db.query(Attendance).filter(Attendance.event_id == ev.id).order_by(Attendance.checked_in_at.desc()).all()
    present = len(rows)
    rate = round((present / ev.expected_students) * 100, 1) if ev.expected_students > 0 else 0.0
    return {
        "event": {
            "id": ev.id,
            "code": ev.code,
            "name": ev.name,
            "course": ev.course,
            "expected_students": ev.expected_students,
            "present_count": present,
            "attendance_rate_percent": rate,
        },
        "records": [
            {
                "id": r.id,
                "roll_number": r.roll_number,
                "student_name": r.student_name,
                "checked_in_at": r.checked_in_at.isoformat(),
            }
            for r in rows
        ],
    }


@app.get("/reports/{code}/csv")
def export_csv(code: str, db: Session = Depends(get_db)):
    ev = db.query(Event).filter(Event.code == code).first()
    if not ev:
        raise HTTPException(status_code=404, detail="Event not found")
    rows = db.query(Attendance).filter(Attendance.event_id == ev.id).order_by(Attendance.checked_in_at.asc()).all()
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["Roll Number", "Student Name", "Event", "Course", "Checked In UTC"])
    for r in rows:
        writer.writerow([r.roll_number, r.student_name, ev.name, ev.course, r.checked_in_at.isoformat()])
    return Response(
        content=buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="attendance_{ev.code}.csv"'},
    )
