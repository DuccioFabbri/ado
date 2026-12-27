
from concurrent.futures import TimeoutError
from dataclasses import dataclass
from pathlib import Path
from queue import Queue
from threading import Thread
from time import perf_counter
from typing import Any

from openai_codex import ApprovalMode, Codex, Sandbox

from ado.infrastructure.session_logger import SessionLogger


class CodexTimeoutError(TimeoutError):
    """Codex execution exceeded its timeout."""


class CodexInterruptionError(RuntimeError):
    """Codex interruption could not be confirmed."""


@dataclass
class CodexExecution:
    thread_id: str
    status: str
    response: str | None
    duration_ms: int | None
    items: list[Any]
    usage: Any | None


class CodexClient:
    """Adapter for executing tasks through the Codex SDK."""

    def __init__(
        self,
        session_logger: SessionLogger | None = None,
    ):
        self.session_logger = session_logger

    @staticmethod
    def _extract_usage(usage: Any | None) -> dict | None:
        if usage is None:
            return None

        fields = (
            "input_tokens",
            "cached_input_tokens",
            "output_tokens",
            "total_tokens",
        )

        return {
            field: getattr(usage, field)
            for field in fields
            if hasattr(usage, field)
        }

    def _write_log(self, record: dict) -> None:
        if self.session_logger is not None:
            self.session_logger.write(record)

    @staticmethod
    def _execute_with_timeout(
        handle,
        codex,
        timeout_seconds: float,
        interrupt_grace_seconds: float,
    ):
        """Execute a Codex turn with a bounded timeout."""

        result_queue = Queue(maxsize=1)

        def run_turn():
            try:
                result_queue.put((True, handle.run()))
            except Exception as exc:
                result_queue.put((False, exc))

        worker = Thread(
            target=run_turn,
            name="ado-codex-worker",
            daemon=True,
        )
        worker.start()
        worker.join(timeout=timeout_seconds)

        # The turn completed within the timeout.
        if not worker.is_alive():
            success, payload = result_queue.get()

            if not success:
                raise payload

            status = str(getattr(payload.status, "value", payload.status))

            if status == "completed":
                return payload

            raise RuntimeError(
                "Codex execution did not complete successfully. "
                f"Status: {status}"
            )

        # Timeout: request interruption.
        try:
            handle.interrupt()
        except Exception as interrupt_error:
            CodexClient._close_and_wait(codex, worker)

            raise CodexInterruptionError(
                "Codex interruption request failed."
            ) from interrupt_error

        # Wait for the actual turn/completed notification.
        worker.join(timeout=interrupt_grace_seconds)

        if worker.is_alive():
            CodexClient._close_and_wait(codex, worker)

            raise CodexInterruptionError(
                "Codex did not confirm interruption within the grace period."
            )

        success, payload = result_queue.get()

        if not success:
            raise CodexInterruptionError(
                "Codex terminated with an error after interruption."
            ) from payload

        status = str(getattr(payload.status, "value", payload.status))

        if status == "interrupted":
            raise CodexTimeoutError(
                f"Codex execution exceeded {timeout_seconds} seconds."
            )

        # The turn may have completed just as the timeout expired.
        if status == "completed":
            return payload

        raise RuntimeError(
            "Codex execution did not complete successfully. "
            f"Status: {status}"
        )

    @staticmethod
    def _close_and_wait(codex, worker):
        """Force process closure and wait for the worker thread."""

        close_error = None

        try:
            codex.close()
        except Exception as exc:
            close_error = exc

        worker.join(timeout=3)

        if worker.is_alive():
            raise CodexInterruptionError(
                "Codex process was closed, but the worker thread "
                "did not terminate."
            ) from close_error

        if close_error is not None:
            raise CodexInterruptionError(
                "Failed to close the Codex process cleanly."
            ) from close_error


    def run_read_only(
        self,
        workspace: Path,
        prompt: str,
        timeout_seconds: float = 300,
        interrupt_grace_seconds: float = 10,
    ) -> CodexExecution:
        return self._run(
            workspace=workspace,
            prompt=prompt,
            sandbox=Sandbox.read_only,
            execution_mode="read_only",
            timeout_seconds=timeout_seconds,
            interrupt_grace_seconds=interrupt_grace_seconds,
        )

    def run_implementation(
        self,
        workspace: Path,
        prompt: str,
        timeout_seconds: float = 1800,
        interrupt_grace_seconds: float = 10,
    ) -> CodexExecution:
        return self._run(
            workspace=workspace,
            prompt=prompt,
            sandbox=Sandbox.workspace_write,
            execution_mode="implementation",
            timeout_seconds=timeout_seconds,
            interrupt_grace_seconds=interrupt_grace_seconds,
        )

    def _run(
        self,
        workspace: Path,
        prompt: str,
        sandbox: Sandbox,
        execution_mode: str,
        timeout_seconds: float,
        interrupt_grace_seconds: float,
    ) -> CodexExecution:

        workspace = workspace.resolve()

        if not workspace.is_dir():
            raise ValueError(f"Workspace does not exist: {workspace}")

        if not prompt.strip():
            raise ValueError("Prompt cannot be empty")

        if timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be positive")

        if interrupt_grace_seconds <= 0:
            raise ValueError("interrupt_grace_seconds must be positive")

        started = perf_counter()
        thread_id = None
        status = "error"

        try:
            with Codex() as codex:

                thread = codex.thread_start(
                    cwd=str(workspace),
                    sandbox=sandbox,
                    approval_mode=ApprovalMode.deny_all,
                )

                thread_id = thread.id

                handle = thread.turn(
                    prompt,
                    cwd=str(workspace),
                    sandbox=sandbox,
                    approval_mode=ApprovalMode.deny_all,
                )

                result = self._execute_with_timeout(
                    handle=handle,
                    codex=codex,
                    timeout_seconds=timeout_seconds,
                    interrupt_grace_seconds=interrupt_grace_seconds,
                )

                status = str(
                    getattr(result.status, "value", result.status)
                ).rsplit(".", 1)[-1].lower()

                execution = CodexExecution(
                    thread_id=thread_id,
                    status=status,
                    response=result.final_response,
                    duration_ms=result.duration_ms,
                    items=result.items,
                    usage=result.usage,
                )

        except Exception as exc:

            duration_ms = int(
                (perf_counter() - started) * 1000
            )

            if isinstance(exc, CodexTimeoutError):
                outcome = "timeout"
                status = "interrupted"
            elif isinstance(exc, CodexInterruptionError):
                outcome = "interruption_uncertain"
                status = "unknown"
            else:
                outcome = "failure"

            record = {
                "component": "CodexClient",
                "operation": "codex_execution",
                "execution_mode": execution_mode,
                "workspace": str(workspace),
                "thread_id": thread_id,
                "status": status,
                "outcome": outcome,
                "duration_ms": duration_ms,
                "usage": None,
                "error": {
                    "type": type(exc).__name__,
                    "message": str(exc),
                },
            }

            try:
                self._write_log(record)
            except Exception as log_error:
                raise exc from log_error

            raise

        # Success logging is deliberately outside the exception handler.
        self._write_log({
            "component": "CodexClient",
            "operation": "codex_execution",
            "execution_mode": execution_mode,
            "workspace": str(workspace),
            "thread_id": thread_id,
            "status": status,
            "outcome": "success",
            "duration_ms": execution.duration_ms,
            "usage": self._extract_usage(execution.usage),
            "error": None,
        })

        return execution
