
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from ado.infrastructure.codex_client import CodexClient
from openai_codex import ApprovalMode, Sandbox
import json

from ado.infrastructure.session_logger import SessionLogger

def test_run_read_only_rejects_missing_workspace(tmp_path):
    client = CodexClient()
    missing_workspace = tmp_path / "missing"

    with pytest.raises(ValueError, match="Workspace does not exist"):
        client.run_read_only(missing_workspace, "Inspect repository")


def test_run_read_only_rejects_empty_prompt(tmp_path):
    client = CodexClient()

    with pytest.raises(ValueError, match="Prompt cannot be empty"):
        client.run_read_only(tmp_path, "   ")


def test_run_read_only_executes_codex_successfully(tmp_path):
    client = CodexClient()

    expected_items = ["item-1", "item-2"]
    expected_usage = SimpleNamespace(total_tokens=100)

    mock_result = SimpleNamespace(
        status="completed",
        final_response="Repository inspection completed.",
        duration_ms=1500,
        items=expected_items,
        usage=expected_usage,
    )

    mock_thread = MagicMock()
    mock_thread.id = "test-thread-123"
    mock_thread.turn.return_value.run.return_value = mock_result

    mock_codex = MagicMock()
    mock_codex.thread_start.return_value = mock_thread

    with patch(
        "ado.infrastructure.codex_client.Codex"
    ) as mock_codex_class:

        mock_codex_class.return_value.__enter__.return_value = mock_codex

        result = client.run_read_only(
            tmp_path,
            "Inspect repository without modifying files.",
        )

    # Verifica il risultato restituito
    assert result.thread_id == "test-thread-123"
    assert result.status == "completed"
    assert result.response == "Repository inspection completed."
    assert result.duration_ms == 1500
    assert result.items == expected_items
    assert result.usage is expected_usage

    # Verifica la configurazione della sessione Codex
    mock_codex.thread_start.assert_called_once_with(
        cwd=str(tmp_path.resolve()),
        sandbox=Sandbox.read_only,
        approval_mode=ApprovalMode.deny_all,
    )

    # Verifica la configurazione dell'esecuzione
    mock_thread.turn.assert_called_once_with(
        "Inspect repository without modifying files.",
        cwd=str(tmp_path.resolve()),
        sandbox=Sandbox.read_only,
        approval_mode=ApprovalMode.deny_all,
    )


def test_run_read_only_raises_when_codex_start_fails(tmp_path):
    client = CodexClient()

    with patch(
        "ado.infrastructure.codex_client.Codex"
    ) as mock_codex_class:

        mock_codex = mock_codex_class.return_value.__enter__.return_value
        mock_codex.thread_start.side_effect = RuntimeError(
            "Codex startup failed"
        )

        with pytest.raises(RuntimeError, match="Codex startup failed"):
            client.run_read_only(tmp_path, "Inspect repository")


def test_run_read_only_raises_when_codex_execution_fails(tmp_path):
    client = CodexClient()

    mock_thread = MagicMock()
    mock_thread.id = "test-thread-123"
    mock_thread.turn.return_value.run.side_effect = RuntimeError(
        "Codex execution failed"
    )

    with patch(
        "ado.infrastructure.codex_client.Codex"
    ) as mock_codex_class:

        mock_codex = mock_codex_class.return_value.__enter__.return_value
        mock_codex.thread_start.return_value = mock_thread

        with pytest.raises(RuntimeError, match="Codex execution failed"):
            client.run_read_only(tmp_path, "Inspect repository")


@pytest.mark.parametrize(
    "status",
    ["failed", "cancelled", "interrupted"],
)
def test_run_read_only_rejects_incomplete_execution(tmp_path, status):
    client = CodexClient()

    mock_result = SimpleNamespace(
        status=status,
        final_response="Partial response",
        duration_ms=1000,
        items=[],
        usage=None,
    )

    mock_thread = MagicMock()
    mock_thread.id = "test-thread-123"
    mock_thread.turn.return_value.run.return_value = mock_result

    with patch(
        "ado.infrastructure.codex_client.Codex"
    ) as mock_codex_class:

        mock_codex = mock_codex_class.return_value.__enter__.return_value
        mock_codex.thread_start.return_value = mock_thread

        with pytest.raises(
            RuntimeError,
            match=f"Status: {status}",
        ):
            client.run_read_only(tmp_path, "Inspect repository")

def test_run_read_only_writes_success_log(tmp_path):
    log_path = tmp_path / "logs" / "sessions.jsonl"
    logger = SessionLogger(log_path)

    client = CodexClient(session_logger=logger)

    mock_result = SimpleNamespace(
        status="completed",
        final_response="Inspection completed",
        duration_ms=1000,
        items=[],
        usage=SimpleNamespace(
            input_tokens=100,
            cached_input_tokens=20,
            output_tokens=30,
            total_tokens=130,
        ),
    )

    mock_thread = MagicMock()
    mock_thread.id = "test-thread-456"
    mock_thread.turn.return_value.run.return_value = mock_result

    mock_codex = MagicMock()
    mock_codex.thread_start.return_value = mock_thread

    with patch(
        "ado.infrastructure.codex_client.Codex"
    ) as mock_codex_class:

        mock_codex_class.return_value.__enter__.return_value = mock_codex

        result = client.run_read_only(
            tmp_path,
            "Inspect repository",
        )

    records = [
        json.loads(line)
        for line in log_path.read_text(encoding="utf-8").splitlines()
    ]

    assert len(records) == 1

    record = records[0]

    assert record["operation"] == "codex_execution"
    assert record["outcome"] == "success"
    assert record["thread_id"] == "test-thread-456"
    assert record["usage"]["input_tokens"] == 100
    assert record["usage"]["output_tokens"] == 30
    assert record["error"] is None

    assert result.status == "completed"


def test_run_read_only_writes_failure_log(tmp_path):
    log_path = tmp_path / "sessions.jsonl"
    logger = SessionLogger(log_path)

    client = CodexClient(session_logger=logger)

    with patch(
        "ado.infrastructure.codex_client.Codex"
    ) as mock_codex_class:

        mock_codex = mock_codex_class.return_value.__enter__.return_value

        mock_codex.thread_start.side_effect = RuntimeError(
            "Codex startup failed"
        )

        with pytest.raises(RuntimeError, match="Codex startup failed"):
            client.run_read_only(tmp_path, "Inspect repository")

    records = [
        json.loads(line)
        for line in log_path.read_text(encoding="utf-8").splitlines()
    ]

    assert len(records) == 1

    record = records[0]

    assert record["outcome"] == "failure"
    assert record["status"] == "error"
    assert record["thread_id"] is None
    assert record["error"]["type"] == "RuntimeError"
    assert record["error"]["message"] == "Codex startup failed"


def test_run_implementation_executes_codex_with_workspace_write(
    tmp_path,
):
    client = CodexClient()

    expected_items = ["item-1", "item-2"]
    expected_usage = SimpleNamespace(total_tokens=150)

    mock_result = SimpleNamespace(
        status="completed",
        final_response="Implementation completed.",
        duration_ms=2500,
        items=expected_items,
        usage=expected_usage,
    )

    mock_thread = MagicMock()
    mock_thread.id = "implementation-thread-123"
    mock_thread.turn.return_value.run.return_value = mock_result

    mock_codex = MagicMock()
    mock_codex.thread_start.return_value = mock_thread

    with patch(
        "ado.infrastructure.codex_client.Codex"
    ) as mock_codex_class:

        mock_codex_class.return_value.__enter__.return_value = mock_codex

        result = client.run_implementation(
            tmp_path,
            "Implement the approved plan.",
        )

    # Verifica il risultato
    assert result.thread_id == "implementation-thread-123"
    assert result.status == "completed"
    assert result.response == "Implementation completed."
    assert result.duration_ms == 2500
    assert result.items == expected_items
    assert result.usage is expected_usage

    # Verifica la configurazione della sessione Codex
    mock_codex.thread_start.assert_called_once_with(
        cwd=str(tmp_path.resolve()),
        sandbox=Sandbox.workspace_write,
        approval_mode=ApprovalMode.deny_all,
    )

    # Verifica la configurazione del turno
    mock_thread.turn.assert_called_once_with(
        "Implement the approved plan.",
        cwd=str(tmp_path.resolve()),
        sandbox=Sandbox.workspace_write,
        approval_mode=ApprovalMode.deny_all,
    )


def test_run_implementation_writes_execution_mode_to_log(
    tmp_path,
):
    log_path = tmp_path / "logs" / "sessions.jsonl"
    logger = SessionLogger(log_path)

    client = CodexClient(session_logger=logger)

    mock_result = SimpleNamespace(
        status="completed",
        final_response="Implementation completed.",
        duration_ms=1500,
        items=[],
        usage=SimpleNamespace(
            input_tokens=100,
            cached_input_tokens=20,
            output_tokens=30,
            total_tokens=130,
        ),
    )

    mock_thread = MagicMock()
    mock_thread.id = "implementation-thread-456"
    mock_thread.turn.return_value.run.return_value = mock_result

    mock_codex = MagicMock()
    mock_codex.thread_start.return_value = mock_thread

    with patch(
        "ado.infrastructure.codex_client.Codex"
    ) as mock_codex_class:

        mock_codex_class.return_value.__enter__.return_value = mock_codex

        client.run_implementation(
            tmp_path,
            "Implement the approved plan.",
        )

    records = [
        json.loads(line)
        for line in log_path.read_text(encoding="utf-8").splitlines()
    ]

    assert len(records) == 1

    record = records[0]

    assert record["component"] == "CodexClient"
    assert record["operation"] == "codex_execution"
    assert record["execution_mode"] == "implementation"
    assert record["outcome"] == "success"
    assert record["thread_id"] == "implementation-thread-456"
    assert record["usage"]["input_tokens"] == 100
    assert record["error"] is None


def test_run_read_only_writes_execution_mode_to_log(
    tmp_path,
):
    log_path = tmp_path / "logs" / "sessions.jsonl"
    logger = SessionLogger(log_path)

    client = CodexClient(session_logger=logger)

    mock_result = SimpleNamespace(
        status="completed",
        final_response="Inspection completed.",
        duration_ms=1000,
        items=[],
        usage=None,
    )

    mock_thread = MagicMock()
    mock_thread.id = "readonly-thread-123"
    mock_thread.turn.return_value.run.return_value = mock_result

    mock_codex = MagicMock()
    mock_codex.thread_start.return_value = mock_thread

    with patch(
        "ado.infrastructure.codex_client.Codex"
    ) as mock_codex_class:

        mock_codex_class.return_value.__enter__.return_value = mock_codex

        client.run_read_only(
            tmp_path,
            "Inspect repository.",
        )

    records = [
        json.loads(line)
        for line in log_path.read_text(encoding="utf-8").splitlines()
    ]

    assert len(records) == 1

    record = records[0]

    assert record["component"] == "CodexClient"
    assert record["operation"] == "codex_execution"
    assert record["execution_mode"] == "read_only"
    assert record["outcome"] == "success"

