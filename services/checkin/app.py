import os
import logging
from datetime import datetime, timezone
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, Column, Integer, String, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.orm import declarative_base, sessionmaker, Session
from sqlalchemy.exc import IntegrityError

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | checkin-service | %(message)s")
logger = logging.getLogger("checkin-service")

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


class CheckInPayload(BaseModel):
    event_code: str = Field(..., min_length=3, max_length=64)
    roll_number: str = Field(..., min_length=1, max_length=50)
    student_name: str = Field(..., min_length=2, max_length=120)


app = FastAPI(title="Check-In Service", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


@app.get("/health")
def health():
    return {"status": "ok", "service": "checkin"}


@app.post("/checkin", status_code=201)
def create_checkin(payload: CheckInPayload, db: Session = Depends(get_db)):
    ev = db.query(Event).filter(Event.code == payload.event_code.strip()).first()
    if not ev:
        raise HTTPException(status_code=404, detail="Invalid event code")

    now = datetime.now(timezone.utc)
    exp = ev.expires_at if ev.expires_at.tzinfo else ev.expires_at.replace(tzinfo=timezone.utc)
    if now > exp:
        raise HTTPException(status_code=400, detail="QR code expired")

    roll = payload.roll_number.strip().upper()
    name = payload.student_name.strip()

    existing = db.query(Attendance).filter(Attendance.event_id == ev.id, Attendance.roll_number == roll).first()
    if existing:
        raise HTTPException(status_code=409, detail="Duplicate attendance for this roll number")

    rec = Attendance(event_id=ev.id, roll_number=roll, student_name=name)
    db.add(rec)
    try:
        db.commit()
        db.refresh(rec)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Duplicate attendance prevented")

    return {
        "status": "present",
        "message": f"Marked present: {name} ({roll})",
        "event_name": ev.name,
        "checked_in_at": rec.checked_in_at.isoformat(),
    }
