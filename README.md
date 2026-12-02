# QR Attendance Cloud

Microservices QR attendance system: **FastAPI** (QR, Check-in, Report services) + **PostgreSQL** + **Nginx** dashboard,
containerised with **Docker Compose**, tested and built by **GitHub Actions**, deployable to **AWS EC2** (or Kubernetes).

## Quick demo (no Docker, ~1 minute)
Requires Python 3.10+.
```bash
pip install -r requirements-local.txt
python run_local.py
```
Open the URL it prints. Everything (dashboard + 3 services + SQLite) runs on one port.

### Demo flow
1. In **Admin key** type `admin123` and click Save.
2. **Create Attendance Event** (name, course, expected students, validity minutes) -> a QR code appears.
3. Scan the QR with a phone on the same Wi-Fi (or open the link / use the Check-In form) and submit roll number + name.
4. Watch the live attendance table and percentage update (auto-refresh every 5 s).
5. Try the same roll number again -> blocked (duplicate). Click **Rotate QR** -> old QR stops working.
6. Click **Export CSV**.

## Full cloud-style run (Docker)
```bash
cp .env.example .env
docker compose up --build -d      # open http://localhost
```

## Architecture
| Component | Port | Role |
|---|---|---|
| web (Nginx) | 80 | Dashboard + reverse proxy `/api/qr`, `/api/checkin`, `/api/report` |
| qr | 8001 | Create/rotate events, generate QR codes (admin key protected) |
| checkin | 8002 | Validate event + expiry, prevent duplicates |
| report | 8003 | Attendance stats and CSV export |
| db | 5432 | PostgreSQL |

Features: expiring QR codes, QR rotation, duplicate prevention (DB unique constraint), CSV export, health checks,
autoscaling manifests (`k8s/`), CI pipeline (`.github/workflows/ci-cd.yml`), AWS scripts (`aws/`), load test (`loadtest/`).

## Tests
```bash
pip install -r requirements-dev.txt
pytest -v
```
