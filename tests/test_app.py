import os
import shutil
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# Настраиваем окружение до импортов приложения
TMP_ROOT = Path(tempfile.mkdtemp())
os.environ["DATABASE_URL"] = f"sqlite:///{TMP_ROOT / 'test.db'}"
os.environ["STORAGE_DIR"] = str(TMP_ROOT / "storage")

from app.database import Base, engine  # noqa: E402
from app.main import STORAGE_DIR, app, ensure_storage  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def cleanup_tmp_root():
    yield
    shutil.rmtree(TMP_ROOT, ignore_errors=True)


@pytest.fixture(autouse=True)
def reset_state():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    if STORAGE_DIR.exists():
        shutil.rmtree(STORAGE_DIR, ignore_errors=True)
    ensure_storage()
    yield
    if STORAGE_DIR.exists():
        shutil.rmtree(STORAGE_DIR, ignore_errors=True)


@pytest.fixture
def client():
    return TestClient(app)


def test_upload_creates_version_and_file(client):
    resp = client.post(
        "/files/upload",
        files={"file": ("plan.pdf", b"content", "application/pdf")},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["version"] == 1
    assert body["name"] == "plan.pdf" or body["path"].endswith("plan.pdf")
    assert Path(body["path"]).exists()


def test_upload_increments_version_for_same_name(client):
    first = client.post("/files/upload", files={"file": ("plan.pdf", b"a")}).json()
    second = client.post("/files/upload", files={"file": ("plan.pdf", b"b")}).json()

    assert first["version"] == 1
    assert second["version"] == 2

    listed = client.get("/files").json()
    versions = [item["version"] for item in listed if item["name"] == "plan.pdf"]
    assert sorted(versions) == [1, 2]


def test_analyze_and_fetch_analysis(client):
    upload = client.post("/files/upload", files={"file": ("note.txt", b"text")}).json()
    file_id = upload["id"]

    analysis_resp = client.post(f"/files/{file_id}/analyze")
    assert analysis_resp.status_code == 200
    analysis = analysis_resp.json()
    assert analysis["file_id"] == file_id
    assert "Файл" in analysis["result_text"]

    fetched = client.get(f"/files/{file_id}/analysis")
    assert fetched.status_code == 200
    fetched_body = fetched.json()
    assert fetched_body["id"] == analysis["id"]
    assert fetched_body["file_id"] == file_id

