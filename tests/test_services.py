import importlib
from datetime import datetime, timedelta, timezone
from fastapi.testclient import TestClient

ADMIN = {"X-Admin-Key": "admin123"}
EVENT = {"name": "Cloud 101", "course": "CSBS", "expected_students": 4, "ttl_minutes": 30}


def load():
    import services.qr.app as qr
    import services.checkin.app as ci
    import services.report.app as rp
    for m in (qr, ci, rp):
        importlib.reload(m)
    return qr, ci, rp, TestClient(qr.app), TestClient(ci.app), TestClient(rp.app)


def test_qr_service_flow(temp_sqlite_db):
    qr, _, _, qc, _, _ = load()
    assert qc.get("/health").status_code == 200
    assert qc.post("/events", json=EVENT).status_code == 401
    created = qc.post("/events", headers=ADMIN, json=EVENT)
    assert created.status_code == 201
    body = created.json()
    assert f"/?event={body['code']}" in body["checkin_url"]
    assert body["qr_data_url"].startswith("data:image/png;base64,")
    assert qc.get(f"/events/{body['code']}/qr.png").headers["content-type"] == "image/png"
    assert len(qc.get("/events").json()) == 1


def test_rotate_invalidates_old_code(temp_sqlite_db):
    _, _, _, qc, cc, _ = load()
    old = qc.post("/events", headers=ADMIN, json=EVENT).json()["code"]
    new = qc.post(f"/events/{old}/rotate", headers=ADMIN, json={"ttl_minutes": 30}).json()["code"]
    assert new != old
    r = cc.post("/checkin", json={"event_code": old, "roll_number": "1", "student_name": "Asha"})
    assert r.status_code == 404


def test_checkin_report_csv(temp_sqlite_db):
    _, _, _, qc, cc, rc = load()
    code = qc.post("/events", headers=ADMIN, json=EVENT).json()["code"]

    ok = cc.post("/checkin", json={"event_code": code, "roll_number": "cs01", "student_name": "Asha"})
    assert ok.status_code == 201 and ok.json()["status"] == "present"

    dup = cc.post("/checkin", json={"event_code": code, "roll_number": "CS01", "student_name": "Asha"})
    assert dup.status_code == 409  # same roll, different case

    bad = cc.post("/checkin", json={"event_code": "nope123", "roll_number": "2", "student_name": "Ravi"})
    assert bad.status_code == 404

    cc.post("/checkin", json={"event_code": code, "roll_number": "CS02", "student_name": "Ravi"})
    rep = rc.get(f"/reports/{code}").json()
    assert rep["event"]["present_count"] == 2
    assert rep["event"]["attendance_rate_percent"] == 50.0

    csv_resp = rc.get(f"/reports/{code}/csv")
    assert csv_resp.status_code == 200
    assert "CS01" in csv_resp.text and "Roll Number" in csv_resp.text


def test_expired_qr_rejected(temp_sqlite_db):
    qr, _, _, qc, cc, _ = load()
    code = qc.post("/events", headers=ADMIN, json=EVENT).json()["code"]
    db = qr.SessionLocal()
    ev = db.query(qr.Event).first()
    ev.expires_at = datetime.now(timezone.utc) - timedelta(hours=1)
    db.commit()
    db.close()
    r = cc.post("/checkin", json={"event_code": code, "roll_number": "1", "student_name": "Asha"})
    assert r.status_code == 400 and "expired" in r.json()["detail"].lower()


def test_local_all_in_one_app(temp_sqlite_db):
    load()
    import local_app
    importlib.reload(local_app)
    c = TestClient(local_app.app)
    page = c.get("/")
    assert page.status_code == 200 and "Student Check-In" in page.text
    code = c.post("/api/qr/events", headers=ADMIN, json=EVENT).json()["code"]
    assert c.post("/api/checkin/checkin", json={"event_code": code, "roll_number": "7", "student_name": "Meera"}).status_code == 201
    assert c.get(f"/api/report/reports/{code}").json()["event"]["present_count"] == 1
