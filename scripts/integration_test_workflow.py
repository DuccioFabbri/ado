
import json
import tempfile
from pathlib import Path
from types import SimpleNamespace

from ado.infrastructure.session_logger import SessionLogger
from ado.workflow.models import WorkflowState, ReviewDecision
from ado.workflow.runner import WorkflowRunner


class FakeCodexClient:
    def run_read_only(self, workspace, prompt):
        return SimpleNamespace(
            status="completed",
            response="Implementation plan for AttemptService.",
        )


class FakeReviewerClient:
    def review_plan(self, requirements, plan):
        return SimpleNamespace(
            decision=ReviewDecision.APPROVED,
            summary="Plan approved.",
            findings=[],
            required_changes=[],
        )


def main():
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_path = Path(temp_dir)
        workspace = temp_path / "workspace"
        workspace.mkdir()

        log_path = temp_path / "logs" / "workflow.jsonl"

        logger = SessionLogger(log_path)

        state = WorkflowState(
            workflow_id="integration-test-001",
            requirements="Implement an AttemptService",
            workspace=workspace,
        )

        runner = WorkflowRunner(
            codex_client=FakeCodexClient(),
            reviewer_client=FakeReviewerClient(),
            session_logger=logger,
        )

        result = runner.run_planning(state)

        # Verify workflow result.
        assert result.status.value == "implementing"
        assert result.plan is not None

        # Verify log file.
        assert log_path.exists()

        with log_path.open("r", encoding="utf-8") as file:
            records = [
                json.loads(line)
                for line in file
                if line.strip()
            ]

        # Verify events.
        events = [record["event"] for record in records]

        expected_events = [
            "planning_started",
            "plan_generated",
            "plan_review_started",
            "plan_review_completed",
            "workflow_transitioned",
        ]

        assert events == expected_events, (
            f"Unexpected events: {events}"
        )

        # Verify common fields.
        for record in records:
            assert record["workflow_id"] == "integration-test-001"
            assert record["component"] == "WorkflowRunner"
            assert "timestamp" in record
            assert "status" in record

        # Verify review decision.
        review_record = next(
            record
            for record in records
            if record["event"] == "plan_review_completed"
        )

        assert review_record["decision"] == "APPROVED"

        # Verify transition.
        transition_record = next(
            record
            for record in records
            if record["event"] == "workflow_transitioned"
        )

        assert transition_record["from_status"] == "plan_review"
        assert transition_record["to_status"] == "implementing"

        print("Integration test passed.")
        print(f"Workflow status: {result.status.value}")
        print(f"Log records: {len(records)}")
        print(f"Events: {events}")
        print(f"Log file: {log_path}")


if __name__ == "__main__":
    main()
