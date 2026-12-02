"""Run the whole project locally with one command:  python run_local.py"""
import os
import socket
import uvicorn

PORT = int(os.getenv("PORT", "8000"))


def lan_ip() -> str:
    # The QR code must contain an address a phone on the same Wi-Fi can open.
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


def main():
    ip = lan_ip()
    os.environ.setdefault("DATABASE_URL", "sqlite:///local_qr_attendance.db")
    os.environ.setdefault("ADMIN_KEY", "admin123")
    os.environ.setdefault("PUBLIC_BASE_URL", f"http://{ip}:{PORT}")
    print("\n=== QR Attendance ===")
    print(f"Open on this computer : http://127.0.0.1:{PORT}")
    print(f"Phones (same Wi-Fi)   : {os.environ['PUBLIC_BASE_URL']}")
    print(f"Admin key             : {os.environ['ADMIN_KEY']}\n")
    uvicorn.run("local_app:app", host="0.0.0.0", port=PORT)


if __name__ == "__main__":
    main()
