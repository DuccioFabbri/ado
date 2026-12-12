
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory

from ado.infrastructure.codex_client import CodexClient
from ado.infrastructure.reviewer_client import ReviewerClient
from ado.infrastructure.session_logger import SessionLogger
from ado.workflow.models import WorkflowState, WorkflowStatus
from ado.workflow.runner import WorkflowRunner


def create_test_project(workspace: Path) -> None:
    """Create a minimal Python project for the live test."""

    (workspace / "src").mkdir(parents=True)
    (workspace / "tests").mkdir()

    (workspace / "README.md").write_text(
        """# Calculator

A minimal Python calculator project.

## Current functionality

The module supports addition and subtraction.

## Requested change

Add multiplication and division functions.

Division must handle division by zero explicitly.
The implementation must include unit tests for the new functions.
""",
        encoding="utf-8",
    )

    (workspace / "src" / "calculator.py").write_text(
        """def add(a, b):
    return a + b


def subtract(a, b):
    return a - b
""",
        encoding="utf-8",
    )

    (workspace / "tests" / "test_calculator.py").write_text(
        """from src.calculator import add, subtract


def test_add():
    assert add(2, 3) == 5


def test_subtract():
    assert subtract(5, 3) == 2
""",
        encoding="utf-8",
    )


def main() -> None:
    project_root = Path(__file__).resolve().parents[1]

    # Persistent log file, with a unique name for each execution.
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_path = project_root / "logs" / f"live_planning_{timestamp}.jsonl"

    session_logger = SessionLogger(log_path)

    # Initialize the real clients.
    codex_client = CodexClient(
        session_logger=session_logger,
    )

    reviewer_client = ReviewerClient.from_env()

    runner = WorkflowRunner(
        codex_client=codex_client,
        reviewer_client=reviewer_client,
        session_logger=session_logger,
    )

    # Create an isolated temporary workspace.
    with TemporaryDirectory(prefix="ado_live_test_") as temp_dir:
        workspace = Path(temp_dir)
        create_test_project(workspace)

        state = WorkflowState(
            workflow_id=f"live-test-{timestamp}",
            requirements=(
                "Extend the calculator project with multiplication "
                "and division. Division must handle division by zero. "
                "Add unit tests for both new functions. "
                "Prepare an implementation plan only. "
                "Do not modify any files."
            ),
            workspace=workspace,
        )

        print("Starting live planning test...")
        print(f"Workspace: {workspace}")
        print(f"Log file: {log_path}")
        print()

        result = runner.run_planning(state)

        print("Workflow execution completed.")
        print(f"Final status: {result.status.value}")

        if state.failure_reason:
            print(f"Failure reason: {state.failure_reason}")

        if state.plan:
            print("\n--- Generated plan ---")
            print(state.plan)

        if state.review_feedback:
            print("\n--- Reviewer feedback ---")
            print(f"Decision: {state.review_feedback.decision.value}")
            print(f"Summary: {state.review_feedback.summary}")

            if state.review_feedback.findings:
                print("Findings:")
                for finding in state.review_feedback.findings:
                    print(f"- {finding}")

            if state.review_feedback.required_changes:
                print("Required changes:")
                for change in state.review_feedback.required_changes:
                    print(f"- {change}")

        print(f"\nLog file: {log_path}")

        if result.status == WorkflowStatus.FAILED:
            raise SystemExit("Live planning test failed.")

        if not state.plan:
            raise SystemExit("No plan was generated.")


if __name__ == "__main__":
    main()
