# /opt/bmas/daemon/tests/test_upload.py
"""
Tests for the file upload pipeline (routes/files.py).

Uses FastAPI TestClient with an in-memory SQLite database.
conftest.py injects a fake config module so routes/files.py can be
imported without triggering config.py's sys.exit(1).
"""

import asyncio
import os

import pytest

# conftest.py already injected fake config and added src to path


@pytest.fixture(autouse=True)
def mock_config(monkeypatch, tmp_path):
    """Override storage config to use temp directories."""
    upload_dir = str(tmp_path / "uploads")
    os.makedirs(upload_dir, exist_ok=True)

    # Patch the fake config module values
    import config
    monkeypatch.setattr(config, "STORAGE_ENABLED", True)
    monkeypatch.setattr(config, "STORAGE_USER_MEDIA_DIR", upload_dir)
    monkeypatch.setattr(config, "STORAGE_MAX_UPLOAD_MB", 1)  # 1MB for tests
    monkeypatch.setattr(config, "STORAGE_ALLOWED_TYPES", {"pdf", "txt", "md", "csv", "json", "png"})
    monkeypatch.setattr(config, "STORAGE_PDF_EXTRACTION", "pymupdf")
    monkeypatch.setattr(config, "STORAGE_EXTRACTION_MAX_CHARS", 1000)
    monkeypatch.setattr(config, "BMAS_NODE_KEY", "")

    # Also patch the module-level computed values in routes.files
    # (these were captured at import time from config)
    import routes.files as rf
    monkeypatch.setattr(rf, "STORAGE_USER_MEDIA_DIR", upload_dir)
    monkeypatch.setattr(rf, "_MAX_UPLOAD_BYTES", 1 * 1024 * 1024)
    monkeypatch.setattr(rf, "STORAGE_ENABLED", True)
    monkeypatch.setattr(rf, "STORAGE_ALLOWED_TYPES", {"pdf", "txt", "md", "csv", "json", "png"})
    monkeypatch.setattr(rf, "STORAGE_PDF_EXTRACTION", "pymupdf")
    monkeypatch.setattr(rf, "STORAGE_EXTRACTION_MAX_CHARS", 1000)
    monkeypatch.setattr(rf, "BMAS_NODE_KEY", "")


@pytest.fixture
def db_path(tmp_path, monkeypatch):
    """Use a temp SQLite database."""
    path = str(tmp_path / "test.db")
    monkeypatch.setattr("database.DB_PATH", path)
    asyncio.run(
        _init_test_db(path)
    )
    return path


async def _init_test_db(path):
    import database as db
    db.DB_PATH = path
    await db.init_db()


@pytest.fixture
def task_id(db_path):
    """Create a test task and return its ID."""
    tid = "task-test123"
    asyncio.run(
        _create_test_task(tid)
    )
    return tid


async def _create_test_task(tid):
    import database as db
    await db.create_task(tid, "Test task", "This is a test task")


@pytest.fixture
def client(db_path, mock_config):
    """FastAPI test client."""
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from routes.files import router

    test_app = FastAPI()
    test_app.include_router(router)
    return TestClient(test_app)


class TestUploadValidation:
    def test_upload_valid_txt(self, client, task_id, monkeypatch):
        """Upload a valid text file."""
        content = b"Hello, this is a test file."
        response = client.post(
            f"/tasks/{task_id}/files",
            files={"file": ("test.txt", content, "text/plain")},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["filename"] == "test.txt"
        assert data["bytes"] == len(content)
        assert data["sha256"]
        assert data["extracted_chars"] > 0

    def test_upload_exceeds_size_limit(self, client, task_id):
        """File larger than max_upload_mb should be rejected with 413."""
        content = b"x" * (2 * 1024 * 1024)  # 2MB > 1MB limit
        response = client.post(
            f"/tasks/{task_id}/files",
            files={"file": ("big.txt", content, "text/plain")},
        )
        assert response.status_code == 413
        assert "too large" in response.json()["error"].lower()

    def test_upload_disallowed_type(self, client, task_id):
        """File with disallowed extension should be rejected."""
        response = client.post(
            f"/tasks/{task_id}/files",
            files={"file": ("malware.exe", b"MZ", "application/octet-stream")},
        )
        assert response.status_code == 422
        assert "not allowed" in response.json()["error"].lower()

    def test_upload_sanitizes_filename(self, client, task_id):
        """Filename with traversal should be sanitized."""
        response = client.post(
            f"/tasks/{task_id}/files",
            files={"file": ("../../etc/passwd.txt", b"test", "text/plain")},
        )
        assert response.status_code == 200
        data = response.json()
        assert ".." not in data["filename"]
        assert "/" not in data["filename"]

    def test_upload_empty_file(self, client, task_id):
        """Empty files should be rejected."""
        response = client.post(
            f"/tasks/{task_id}/files",
            files={"file": ("empty.txt", b"", "text/plain")},
        )
        assert response.status_code == 422

    def test_upload_nonexistent_task(self, client):
        """Upload to nonexistent task should 404."""
        response = client.post(
            "/tasks/task-nonexistent/files",
            files={"file": ("test.txt", b"hello", "text/plain")},
        )
        assert response.status_code == 404

    @pytest.mark.parametrize("bad_task_id", ["..", "../evil", "task/sub", "task\\sub", "task.dot"])
    def test_upload_rejects_traversal_task_id(self, client, tmp_path, bad_task_id):
        """Malformed or traversal task_id is rejected before touching disk."""
        from io import BytesIO
        from urllib.parse import quote

        from fastapi import UploadFile

        import routes.files as rf

        encoded = quote(bad_task_id, safe="")
        response = client.post(
            f"/tasks/{encoded}/files",
            files={"file": ("test.txt", b"hello", "text/plain")},
        )
        assert response.status_code in (400, 404)

        upload = UploadFile(filename="test.txt", file=BytesIO(b"hello"))
        with pytest.raises(rf.FileUploadError) as raised:
            asyncio.run(rf.store_task_file(bad_task_id, upload, announce=False))
        assert raised.value.status_code == 400
        assert not (tmp_path / "evil").exists()

    def test_list_files(self, client, task_id):
        """List files after upload."""
        # Upload a file first
        client.post(
            f"/tasks/{task_id}/files",
            files={"file": ("test.txt", b"hello", "text/plain")},
        )

        response = client.get(f"/tasks/{task_id}/files")
        assert response.status_code == 200
        data = response.json()
        assert len(data["files"]) == 1
        assert data["files"][0]["name"] == "test.txt"


class TestExtractionCaps:
    def test_text_extraction_within_cap(self, client, task_id):
        """Extracted text should respect extraction_max_chars."""
        content = b"x" * 500  # Within 1000 char cap
        response = client.post(
            f"/tasks/{task_id}/files",
            files={"file": ("data.txt", content, "text/plain")},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["extracted_chars"] == 500

    def test_text_extraction_truncates(self, client, task_id):
        """Text longer than cap should be truncated."""
        content = b"y" * 2000  # Exceeds 1000 char cap
        response = client.post(
            f"/tasks/{task_id}/files",
            files={"file": ("long.txt", content, "text/plain")},
        )
        assert response.status_code == 200
        data = response.json()
        # Should be truncated to around max_chars + marker
        assert data["extracted_chars"] < 2000


class TestFileTextEndpoint:
    """Tests for the /text endpoint (B5 fix: sidecar extracted text)."""

    def test_get_extracted_text(self, client, task_id):
        """Extracted text should be retrievable via /text endpoint."""
        content = b"This is extracted content."
        # Upload
        resp = client.post(
            f"/tasks/{task_id}/files",
            files={"file": ("sample.txt", content, "text/plain")},
        )
        assert resp.status_code == 200
        file_id = resp.json()["file_id"]

        # Get text
        text_resp = client.get(f"/tasks/{task_id}/files/{file_id}/text")
        assert text_resp.status_code == 200
        data = text_resp.json()
        assert data["extracted_text"] == "This is extracted content."
        assert data["extracted_chars"] > 0

        stored = asyncio.run(_task_files(task_id))
        from core.orchestrator import build_attachment_context

        context = build_attachment_context(stored)
        assert context[0]["file_id"] == file_id
        assert context[0]["text_preview"] == "This is extracted content."


class TestAtomicTaskSubmission:
    """Test the Mission Control multipart admission contract."""

    @pytest.fixture
    def submission_client(self, db_path, mock_config, monkeypatch):
        from fastapi import FastAPI
        from fastapi.testclient import TestClient

        import routes.submit as submit

        class Runtime:
            @classmethod
            async def capture_configuration(cls, _overrides=None):
                return {
                    "variant": "classic",
                    "configuration_schema_version": "1",
                }

        previous_queue = submit._task_queue
        previous_ids = set(submit._scheduled_ids)
        submit._task_queue = asyncio.Queue(maxsize=5)
        submit._scheduled_ids.clear()
        monkeypatch.setattr(
            submit, "require_admissible_runtime", lambda _key: Runtime,
        )

        test_app = FastAPI()
        test_app.include_router(submit.router)
        yield TestClient(test_app), submit

        submit._task_queue = previous_queue
        submit._scheduled_ids.clear()
        submit._scheduled_ids.update(previous_ids)

    def test_files_exist_before_queue_admission(self, submission_client):
        client, submit = submission_client
        response = client.post(
            "/submit-with-files",
            data={"task": "Read the attached brief", "variant": "classic"},
            files=[
                ("files", ("brief.txt", b"Atomic attachment", "text/plain")),
            ],
        )

        assert response.status_code == 202
        task_id = response.json()["task_id"]
        stored = asyncio.run(_task_files(task_id))
        assert [item["name"] for item in stored] == ["brief.txt"]
        assert submit._task_queue is not None
        queued = submit._task_queue.get_nowait()
        submit._task_queue.task_done()
        assert queued.task_id == task_id

    def test_invalid_file_removes_staged_task(self, submission_client):
        client, submit = submission_client
        response = client.post(
            "/submit-with-files",
            data={"task": "Read this executable", "variant": "classic"},
            files=[
                ("files", ("bad.exe", b"MZ", "application/octet-stream")),
            ],
        )

        assert response.status_code == 422
        assert response.json()["detail"]["code"] == "attachment_invalid"
        assert asyncio.run(_task_count()) == 0
        assert submit._task_queue is not None
        assert submit._task_queue.empty()


async def _task_files(task_id):
    import database as db

    return await db.get_task_files(task_id)


async def _task_count():
    import database as db

    return len(await db.list_tasks(limit=100, offset=0))


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
