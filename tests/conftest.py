import os, tempfile, pytest


@pytest.fixture(autouse=True)
def temp_sqlite_db(monkeypatch):
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{path}")
    monkeypatch.setenv("ADMIN_KEY", "admin123")
    yield
    try:
        os.remove(path)
    except OSError:
        pass