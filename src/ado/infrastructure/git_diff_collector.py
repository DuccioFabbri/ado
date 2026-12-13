
import subprocess
from pathlib import Path


class GitDiffCollectorError(RuntimeError):
    """Raised when Git changes cannot be collected."""


class GitDiffCollector:
    """Collect tracked and untracked changes without modifying the repository."""

    def collect(self, workspace: Path) -> str:
        workspace = Path(workspace).resolve()

        if not workspace.exists() or not workspace.is_dir():
            raise ValueError(f"Invalid workspace: {workspace}")

        diff = self._run_git(
            workspace,
            ["diff", "--no-ext-diff", "--unified=3", "HEAD", "--"],
        )

        untracked = self._run_git(
            workspace,
            ["ls-files", "--others", "--exclude-standard"],
        )

        sections = []

        if diff.strip():
            sections.append("## Tracked file changes\n" + diff)

        for relative_path in untracked.splitlines():
            relative_path = relative_path.strip()
            if not relative_path:
                continue

            file_path = (workspace / relative_path).resolve()

            if not file_path.is_relative_to(workspace):
                raise GitDiffCollectorError(
                    f"File outside workspace: {relative_path}"
                )

            if not file_path.is_file():
                continue

            try:
                content = file_path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue

            if "\x00" in content:
                continue

            sections.append(
                f"## New file: {relative_path}\n"
                f"```text\n{content}\n```"
            )

        if not sections:
            return "No changes detected."

        return "\n\n".join(sections)

    @staticmethod
    def _run_git(workspace: Path, arguments: list[str]) -> str:
        try:
            result = subprocess.run(
                ["git", "-C", str(workspace), *arguments],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=30,
                shell=False,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise GitDiffCollectorError(
                f"Unable to execute Git: {exc}"
            ) from exc

        if result.returncode != 0:
            raise GitDiffCollectorError(
                result.stderr.strip() or "Git command failed."
            )

        return result.stdout
