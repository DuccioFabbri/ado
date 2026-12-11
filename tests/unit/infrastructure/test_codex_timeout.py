
from threading import Event
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from ado.infrastructure.codex_client import (
    CodexClient,
    CodexTimeoutError,
    CodexInterruptionError,
)


def make_result(status):
    return SimpleNamespace(
        status=status,
        final_response="Test response",
        duration_ms=100,
        items=[],
        usage=None,
    )


def make_codex_mock(handle):
    mock_thread = MagicMock()
    mock_thread.id = "test-thread-123"
    mock_thread.turn.return_value = handle

    mock_codex = MagicMock()
    mock_codex.thread_start.return_value = mock_thread
    mock_codex.__enter__.return_value = mock_codex

    def exit_context(*args):
        mock_codex.close()
        return False

    mock_codex.__exit__.side_effect = exit_context

    return mock_codex, mock_thread


def test_completes_before_timeout(tmp_path):
    handle = MagicMock()
    handle.run.return_value = make_result("completed")

    mock_codex, mock_thread = make_codex_mock(handle)
    client = CodexClient()

    with patch(
        "ado.infrastructure.codex_client.Codex",
        return_value=mock_codex,
    ):
        result = client.run_read_only(
            tmp_path,
            "Inspect repository",
            timeout_seconds=1,
            interrupt_grace_seconds=0.2,
        )

    assert result.status == "completed"
    handle.interrupt.assert_not_called()
    mock_thread.turn.assert_called_once()


def test_timeout_interrupts_codex(tmp_path):
    completed = Event()

    handle = MagicMock()

    def run_turn():
        completed.wait(timeout=2)
        return make_result("interrupted")

    def interrupt_turn():
        completed.set()

    handle.run.side_effect = run_turn
    handle.interrupt.side_effect = interrupt_turn

    mock_codex, _ = make_codex_mock(handle)
    client = CodexClient()

    with patch(
        "ado.infrastructure.codex_client.Codex",
        return_value=mock_codex,
    ):
        with pytest.raises(CodexTimeoutError):
            client.run_read_only(
                tmp_path,
                "Inspect repository",
                timeout_seconds=0.2,
                interrupt_grace_seconds=0.5,
            )

    handle.interrupt.assert_called_once()


def test_unconfirmed_interruption_closes_codex(tmp_path):
    stopped = Event()
    finished = Event()

    handle = MagicMock()

    def run_turn():
        try:
            stopped.wait(timeout=2)

            if not stopped.is_set():
                raise RuntimeError("Codex did not stop")

            raise RuntimeError("Codex process closed")

        finally:
            finished.set()

    handle.run.side_effect = run_turn

    mock_codex, _ = make_codex_mock(handle)

    # La richiesta viene accettata, ma il turno non termina.
    # Solo la chiusura del processo sblocca il worker.
    mock_codex.close.side_effect = lambda: stopped.set()

    client = CodexClient()

    with patch(
        "ado.infrastructure.codex_client.Codex",
        return_value=mock_codex,
    ):
        with pytest.raises(CodexInterruptionError):
            client.run_read_only(
                tmp_path,
                "Inspect repository",
                timeout_seconds=0.2,
                interrupt_grace_seconds=0.1,
            )

    handle.interrupt.assert_called_once()
    mock_codex.close.assert_called()
    assert finished.is_set()

