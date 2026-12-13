
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path
from collections.abc import Sequence


@dataclass(frozen=True)
class TestExecution:
    __test__ = False
    command: tuple[str, ...]
    status: str
    returncode: int | None
    stdout: str
    stderr: str
    duration_ms: int


class TestExecutor:
    """Execute configured test commands in a project workspace."""

    def run(
        self,
        workspace: Path,
        command: Sequence[str],
        timeout_seconds: int = 300,
    ) -> TestExecution:

        workspace = Path(workspace)

        if not workspace.exists() or not workspace.is_dir():
            raise ValueError(
                f"Invalid test workspace: {workspace}"
            )

        if not command or not all(
            isinstance(arg, str) and arg.strip()
            for arg in command
        ):
            raise ValueError("Test command must be a non-empty sequence.")

        if timeout_seconds <= 0:
            raise ValueError("Timeout must be greater than zero.")

        command = tuple(command)
        start_time = time.monotonic()

        try:
            result = subprocess.run(
                command,
                cwd=workspace,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout_seconds,
                shell=False,
                check=False,
            )

            duration_ms = int(
                (time.monotonic() - start_time) * 1000
            )

            return TestExecution(
                command=command,
                status="passed" if result.returncode == 0 else "failed",
                returncode=result.returncode,
                stdout=result.stdout,
                stderr=result.stderr,
                duration_ms=duration_ms,
            )

        except subprocess.TimeoutExpired as exc:
            duration_ms = int(
                (time.monotonic() - start_time) * 1000
            )

            return TestExecution(
                command=command,
                status="timeout",
                returncode=None,
                stdout=self._decode_output(exc.stdout),
                stderr=self._decode_output(exc.stderr),
                duration_ms=duration_ms,
            )

    @staticmethod
    def _decode_output(value: str | bytes | None) -> str:
        if value is None:
            return ""

        if isinstance(value, bytes):
            return value.decode("utf-8", errors="replace")

        return value
