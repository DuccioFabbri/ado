
import subprocess
from pathlib import Path

import pytest

from ado.infrastructure.git_diff_collector import (
    GitDiffCollector,
    GitDiffCollectorError,
)


@pytest.fixture
def git_repo(tmp_path):
    """Create a temporary Git repository with one tracked file."""
    workspace = tmp_path / "repo"
    workspace.mkdir()

    subprocess.run(
        ["git", "init"],
        cwd=workspace,
        check=True,
        capture_output=True,
    )

    subprocess.run(
        ["git", "config", "user.name", "ADO Tests"],
        cwd=workspace,
        check=True,
    )
    subprocess.run(
        ["git", "config", "user.email", "ado-tests@example.com"],
        cwd=workspace,
        check=True,
    )

    tracked_file = workspace / "example.py"
    tracked_file.write_text(
        "def hello():\n    return 'hello'\n",
        encoding="utf-8",
    )

    subprocess.run(
        ["git", "add", "example.py"],
        cwd=workspace,
        check=True,
    )
    subprocess.run(
        ["git", "commit", "-m", "Initial commit"],
        cwd=workspace,
        check=True,
        capture_output=True,
    )

    return workspace


@pytest.fixture
def collector():
    return GitDiffCollector()


def test_collect_tracked_file_changes(git_repo, collector):
    file_path = git_repo / "example.py"
    file_path.write_text(
        "def hello():\n    return 'modified'\n",
        encoding="utf-8",
    )

    result = collector.collect(git_repo)

    assert "Tracked file changes" in result
    assert "return 'hello'" in result
    assert "return 'modified'" in result


def test_collect_staged_changes(git_repo, collector):
    file_path = git_repo / "example.py"
    file_path.write_text(
        "def hello():\n    return 'staged'\n",
        encoding="utf-8",
    )

    subprocess.run(
        ["git", "add", "example.py"],
        cwd=git_repo,
        check=True,
    )

    result = collector.collect(git_repo)

    assert "Tracked file changes" in result
    assert "return 'staged'" in result


def test_collect_untracked_files(git_repo, collector):
    new_file = git_repo / "new_module.py"
    new_file.write_text(
        "def calculate():\n    return 42\n",
        encoding="utf-8",
    )

    result = collector.collect(git_repo)

    assert "New file: new_module.py" in result
    assert "return 42" in result


def test_ignore_binary_untracked_files(git_repo, collector):
    binary_file = git_repo / "image.bin"
    binary_file.write_bytes(b"\x00\x01\x02\x03")

    result = collector.collect(git_repo)

    assert "image.bin" not in result


def test_collect_no_changes(git_repo, collector):
    result = collector.collect(git_repo)

    assert result == "No changes detected."


def test_invalid_workspace_raises_value_error(
    tmp_path,
    collector,
):
    invalid_workspace = tmp_path / "missing"

    with pytest.raises(ValueError, match="Invalid workspace"):
        collector.collect(invalid_workspace)


def test_non_git_directory_raises_collector_error(
    tmp_path,
    collector,
):
    workspace = tmp_path / "not_a_repo"
    workspace.mkdir()

    with pytest.raises(GitDiffCollectorError):
        collector.collect(workspace)


def test_ignored_files_are_not_collected(git_repo, collector):
    gitignore = git_repo / ".gitignore"
    gitignore.write_text("*.log\n", encoding="utf-8")

    log_file = git_repo / "debug.log"
    log_file.write_text("debug information", encoding="utf-8")

    result = collector.collect(git_repo)

    assert "debug.log" not in result
