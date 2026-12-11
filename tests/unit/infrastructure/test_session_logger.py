
import json

from ado.infrastructure.session_logger import SessionLogger


def test_write_creates_log_file_and_directory(tmp_path):
    log_path = tmp_path / "logs" / "sessions.jsonl"
    logger = SessionLogger(log_path)

    logger.write({
        "operation": "codex_execution",
        "outcome": "success",
        "thread_id": "test-123",
    })

    assert log_path.exists()

    records = log_path.read_text(encoding="utf-8").splitlines()

    assert len(records) == 1

    record = json.loads(records[0])

    assert record["operation"] == "codex_execution"
    assert record["outcome"] == "success"
    assert record["thread_id"] == "test-123"
    assert "timestamp" in record


def test_write_appends_multiple_records(tmp_path):
    log_path = tmp_path / "sessions.jsonl"
    logger = SessionLogger(log_path)

    logger.write({
        "operation": "codex_execution",
        "outcome": "success",
    })

    logger.write({
        "operation": "review",
        "outcome": "approved",
    })

    records = [
        json.loads(line)
        for line in log_path.read_text(encoding="utf-8").splitlines()
    ]

    assert len(records) == 2
    assert records[0]["operation"] == "codex_execution"
    assert records[1]["operation"] == "review"


def test_write_preserves_unicode(tmp_path):
    log_path = tmp_path / "sessions.jsonl"
    logger = SessionLogger(log_path)

    logger.write({
        "message": "Esecuzione completata con successo",
    })

    content = log_path.read_text(encoding="utf-8")

    assert "Esecuzione completata con successo" in content
