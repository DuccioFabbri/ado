
import sys

import pytest

from ado.infrastructure.test_executor import TestExecutor


@pytest.fixture
def executor():
    return TestExecutor()


def test_run_returns_passed_when_command_succeeds(
    executor, tmp_path
):
    result = executor.run(
        workspace=tmp_path,
        command=[
            sys.executable,
            "-c",
            "print('Tests passed')",
        ],
    )

    assert result.status == "passed"
    assert result.returncode == 0
    assert "Tests passed" in result.stdout
    assert result.stderr == ""
    assert result.duration_ms >= 0


def test_run_returns_failed_when_command_fails(
    executor, tmp_path
):
    result = executor.run(
        workspace=tmp_path,
        command=[
            sys.executable,
            "-c",
            "print('Test failure'); raise SystemExit(1)",
        ],
    )

    assert result.status == "failed"
    assert result.returncode == 1
    assert "Test failure" in result.stdout


def test_run_returns_timeout_when_command_exceeds_timeout(
    executor, tmp_path
):
    result = executor.run(
        workspace=tmp_path,
        command=[
            sys.executable,
            "-c",
            "import time; time.sleep(5)",
        ],
        timeout_seconds=1,
    )

    assert result.status == "timeout"
    assert result.returncode is None


def test_run_rejects_invalid_workspace(executor, tmp_path):
    invalid_workspace = tmp_path / "missing"

    with pytest.raises(ValueError, match="Invalid test workspace"):
        executor.run(
            workspace=invalid_workspace,
            command=[sys.executable, "-c", "print('test')"],
        )


def test_run_rejects_empty_command(executor, tmp_path):
    with pytest.raises(ValueError, match="non-empty"):
        executor.run(
            workspace=tmp_path,
            command=[],
        )


def test_run_rejects_invalid_timeout(executor, tmp_path):
    with pytest.raises(ValueError, match="Timeout"):
        executor.run(
            workspace=tmp_path,
            command=[sys.executable, "-c", "print('test')"],
            timeout_seconds=0,
        )
