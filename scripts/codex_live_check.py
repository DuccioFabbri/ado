
from pathlib import Path
from tempfile import TemporaryDirectory

from ado.infrastructure.codex_client import CodexClient
from ado.infrastructure.session_logger import SessionLogger


def main():
    project_root = Path(__file__).resolve().parents[1]

    log_path = project_root / "logs" / "codex-integration.jsonl"
    logger = SessionLogger(log_path)

    # Creiamo un workspace temporaneo e indipendente.
    with TemporaryDirectory(prefix="ado-codex-integration-") as temp_dir:
        workspace = Path(temp_dir)

        readme = workspace / "README.md"
        readme.write_text(
            "# ADO Integration Test\n\n"
            "Project: Agentic Development Orchestrator.\n"
            "Purpose: test the Codex SDK integration.\n"
            "Test identifier: ADO-LIVE-001.\n",
            encoding="utf-8",
        )

        prompt = (
            "Inspect the README.md file in this workspace. "
            "Report the project name, purpose and test identifier. "
            "Do not modify, create or delete any files."
        )

        client = CodexClient(session_logger=logger)

        execution = client.run_read_only(
            workspace=workspace,
            prompt=prompt,
            timeout_seconds=120,
            interrupt_grace_seconds=10,
        )

        assert execution.status == "completed"
        assert execution.response
        print(f"Status: {execution.status}")


if __name__ == "__main__":
    main()
