import io
import os
import uuid
import base64
import logging
from datetime import datetime, timedelta, timezone
from fastapi import FastAPI, Depends, HTTPException, Header, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, Column, Integer, String, DateTime
from sqlalchemy.orm import declarative_base, sessionmaker, Session
import qrcode

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | qr-service | %(message)s")
logger = logging.getLogger("qr-service")

ADMIN_KEY = os.getenv("ADMIN_KEY", "admin123")
PUBLIC_BASE_URL = os.getenv("PUBLIC_BASE_URL", "http://localhost").rstrip("/")
DEFAULT_TTL = int(os.getenv("QR_DEFAULT_TTL_MINUTES", "120"))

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


def verify_admin(x_admin_key: str | None = Header(default=None)):
    if x_admin_key != ADMIN_KEY:
        raise HTTPException(status_code=401, detail="Invalid admin key")


class EventCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=160)
    course: str = Field(..., min_length=2, max_length=100)
    expected_students: int = Field(default=60, ge=1, le=2000)
    ttl_minutes: int = Field(default=DEFAULT_TTL, ge=1, le=10080)


class RotateRequest(BaseModel):
    ttl_minutes: int = Field(default=DEFAULT_TTL, ge=1, le=10080)


def checkin_url_for(code: str) -> str:
    return f"{PUBLIC_BASE_URL}/?event={code}"


def qr_base64_for(url: str) -> str:
    qr = qrcode.QRCode(version=1, box_size=8, border=2)
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("utf-8")


def serialize_event(ev: Event) -> dict:
    now = datetime.now(timezone.utc)
    exp = ev.expires_at if ev.expires_at.tzinfo else ev.expires_at.replace(tzinfo=timezone.utc)
    url = checkin_url_for(ev.code)
    return {
        "id": ev.id,
        "code": ev.code,
        "name": ev.name,
        "course": ev.course,
        "expected_students": ev.expected_students,
        "expires_at": exp.isoformat(),
        "is_expired": now > exp,
        "checkin_url": url,
        "qr_data_url": qr_base64_for(url),
        "created_at": ev.created_at.isoformat(),
    }


app = FastAPI(title="QR Service", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


@app.get("/health")
def health():
    return {"status": "ok", "service": "qr"}


@app.get("/events")
def list_events(db: Session = Depends(get_db)):
    return [serialize_event(e) for e in db.query(Event).order_by(Event.created_at.desc()).all()]


@app.get("/events/{code}")
def get_event(code: str, db: Session = Depends(get_db)):
    ev = db.query(Event).filter(Event.code == code).first()
    if not ev:
        raise HTTPException(status_code=404, detail="Event not found")
    return serialize_event(ev)


@app.post("/events", status_code=201, dependencies=[Depends(verify_admin)])
def create_event(payload: EventCreate, db: Session = Depends(get_db)):
    ev = Event(
        code=uuid.uuid4().hex[:10],
        name=payload.name.strip(),
        course=payload.course.strip(),
        expected_students=payload.expected_students,
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=payload.ttl_minutes),
    )
    db.add(ev)
    db.commit()
    db.refresh(ev)
    return serialize_event(ev)


@app.post("/events/{code}/rotate", dependencies=[Depends(verify_admin)])
def rotate_event(code: str, payload: RotateRequest, db: Session = Depends(get_db)):
    ev = db.query(Event).filter(Event.code == code).first()
    if not ev:
        raise HTTPException(status_code=404, detail="Event not found")
    ev.code = uuid.uuid4().hex[:10]
    ev.expires_at = datetime.now(timezone.utc) + timedelta(minutes=payload.ttl_minutes)
    db.commit()
    db.refresh(ev)
    return serialize_event(ev)


@app.get("/events/{code}/qr.png")
def qr_png(code: str, db: Session = Depends(get_db)):
    ev = db.query(Event).filter(Event.code == code).first()
    if not ev:
        raise HTTPException(status_code=404, detail="Event not found")
    img = qrcode.make(checkin_url_for(ev.code))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return Response(content=buf.getvalue(), media_type="image/png")
