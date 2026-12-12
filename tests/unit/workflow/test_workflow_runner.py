
from pathlib import Path
from types import SimpleNamespace

import pytest

from ado.workflow.models import WorkflowState
from ado.workflow.runner import WorkflowRunner

from ado.workflow.models import ReviewDecision, ReviewFeedback

from ado.workflow.models import WorkflowStatus
from ado.workflow.engine import WorkflowTransitionError

class FakeCodexClient:
    def __init__(self, execution):
        self.execution = execution
        self.workspace = None
        self.prompt = None

    def run_read_only(self, workspace, prompt):
        self.workspace = workspace
        self.prompt = prompt
        return self.execution


class FakeReviewerClient:
    def __init__(self, result):
        self.result = result
        self.requirements = None
        self.plan = None

    def review_plan(self, requirements, plan):
        self.requirements = requirements
        self.plan = plan
        return self.result

class FakeSessionLogger:
    def __init__(self):
        self.records = []
        self.should_fail = False

    def write(self, record):
        if self.should_fail:
            raise OSError("Log file unavailable")

        self.records.append(record)    

    
@pytest.fixture
def state():
    return WorkflowState(
        workflow_id="test-runner-001",
        requirements="Implement an AttemptService",
        workspace=Path("./workspace"),
    )


def test_generate_plan_returns_codex_response(state):
    expected_plan = "Implementation plan: create AttemptService."

    fake_codex = FakeCodexClient(
        SimpleNamespace(
            status="completed",
            response=expected_plan,
        )
    )

    runner = WorkflowRunner(
        codex_client=fake_codex,
        reviewer_client=object(),
    )

    result = runner._generate_plan(state)

    assert result == expected_plan
    assert fake_codex.workspace == state.workspace
    assert "Implement an AttemptService" in fake_codex.prompt


def test_generate_plan_rejects_incomplete_execution(state):
    fake_codex = FakeCodexClient(
        SimpleNamespace(
            status="interrupted",
            response="Partial plan",
        )
    )

    runner = WorkflowRunner(
        codex_client=fake_codex,
        reviewer_client=object(),
    )

    with pytest.raises(RuntimeError, match="interrupted"):
        runner._generate_plan(state)


def test_generate_plan_rejects_empty_response(state):
    fake_codex = FakeCodexClient(
        SimpleNamespace(
            status="completed",
            response="   ",
        )
    )

    runner = WorkflowRunner(
        codex_client=fake_codex,
        reviewer_client=object(),
    )

    with pytest.raises(RuntimeError, match="empty"):
        runner._generate_plan(state)


def test_review_plan_returns_approved_feedback(state):
    fake_reviewer = FakeReviewerClient(
        SimpleNamespace(
            decision="APPROVED",
            summary="The plan satisfies the requirements.",
            findings=["Good separation of responsibilities."],
            required_changes=[],
        )
    )

    runner = WorkflowRunner(
        codex_client=object(),
        reviewer_client=fake_reviewer,
    )

    plan = "Implementation plan for AttemptService."
    result = runner._review_plan(state, plan)

    assert isinstance(result, ReviewFeedback)
    assert result.decision == ReviewDecision.APPROVED
    assert result.summary == "The plan satisfies the requirements."
    assert result.findings == ["Good separation of responsibilities."]
    assert result.required_changes == []
    assert fake_reviewer.requirements == state.requirements
    assert fake_reviewer.plan == plan


@pytest.mark.parametrize(
    "decision",
    [
        "APPROVED",
        "CHANGES_REQUIRED",
        "HUMAN_DECISION_REQUIRED",
        "REJECTED",
    ],
)
def test_review_plan_converts_all_decisions(state, decision):
    fake_reviewer = FakeReviewerClient(
        SimpleNamespace(
            decision=decision,
            summary="Review completed.",
            findings=[],
            required_changes=[],
        )
    )

    runner = WorkflowRunner(
        codex_client=object(),
        reviewer_client=fake_reviewer,
    )

    result = runner._review_plan(state, "Test plan")

    assert result.decision == ReviewDecision(decision)


def test_review_plan_rejects_invalid_decision(state):
    fake_reviewer = FakeReviewerClient(
        SimpleNamespace(
            decision="UNKNOWN_DECISION",
            summary="Invalid result.",
            findings=[],
            required_changes=[],
        )
    )

    runner = WorkflowRunner(
        codex_client=object(),
        reviewer_client=fake_reviewer,
    )

    with pytest.raises(RuntimeError, match="invalid decision"):
        runner._review_plan(state, "Test plan")


def make_successful_codex():
    return FakeCodexClient(
        SimpleNamespace(
            status="completed",
            response="Implementation plan for AttemptService.",
        )
    )


def make_reviewer(decision):
    return FakeReviewerClient(
        SimpleNamespace(
            decision=decision,
            summary="Review completed.",
            findings=[],
            required_changes=[],
        )
    )


# COMPLETE PLANNING WORKFLOW


@pytest.mark.parametrize(
    "decision, expected_status",
    [
        ("APPROVED", WorkflowStatus.IMPLEMENTING),
        ("CHANGES_REQUIRED", WorkflowStatus.PLANNING),
        ("HUMAN_DECISION_REQUIRED", WorkflowStatus.HUMAN_REVIEW),
        ("REJECTED", WorkflowStatus.REJECTED),
    ],
)
def test_run_planning_handles_reviewer_decisions(
    state, decision, expected_status
):
    fake_codex = make_successful_codex()
    fake_reviewer = make_reviewer(decision)

    runner = WorkflowRunner(
        codex_client=fake_codex,
        reviewer_client=fake_reviewer,
    )

    result = runner.run_planning(state)

    assert result is state
    assert state.status == expected_status
    assert state.plan == "Implementation plan for AttemptService."
    assert state.review_feedback.decision == ReviewDecision(decision)


def test_run_planning_handles_codex_failure(state):
    fake_codex = FakeCodexClient(
        SimpleNamespace(
            status="failed",
            response="",
        )
    )
    fake_reviewer = make_reviewer("APPROVED")

    runner = WorkflowRunner(
        codex_client=fake_codex,
        reviewer_client=fake_reviewer,
    )

    result = runner.run_planning(state)

    assert result.status == WorkflowStatus.FAILED
    assert "Planning failed" in result.failure_reason
    assert result.plan is None
    assert fake_reviewer.plan is None


def test_run_planning_handles_reviewer_failure(state):

    class FailingReviewerClient:
        def review_plan(self, requirements, plan):
            raise RuntimeError("Reviewer API unavailable")

    runner = WorkflowRunner(
        codex_client=make_successful_codex(),
        reviewer_client=FailingReviewerClient(),
    )

    result = runner.run_planning(state)

    assert result.status == WorkflowStatus.FAILED
    assert "Plan review failed" in result.failure_reason
    assert result.plan == "Implementation plan for AttemptService."


def test_run_planning_rejects_invalid_initial_state(state):
    runner = WorkflowRunner(
        codex_client=make_successful_codex(),
        reviewer_client=make_reviewer("APPROVED"),
    )

    # Put the workflow in PLANNING before invoking the runner.
    runner.workflow_engine.transition(
        state,
        WorkflowStatus.PLANNING,
    )

    with pytest.raises(WorkflowTransitionError):
        runner.run_planning(state)

    assert state.status == WorkflowStatus.PLANNING


def test_run_planning_logs_events(state):
    fake_logger = FakeSessionLogger()

    runner = WorkflowRunner(
        codex_client=make_successful_codex(),
        reviewer_client=make_reviewer("APPROVED"),
        session_logger=fake_logger,
    )

    runner.run_planning(state)

    events = [record["event"] for record in fake_logger.records]
    
    assert events == [
        "planning_started",
        "plan_generated",
        "plan_review_started",
        "plan_review_completed",
        "workflow_transitioned",
    ]

def test_run_planning_logs_review_decision(state):
    fake_logger = FakeSessionLogger()

    runner = WorkflowRunner(
        codex_client=make_successful_codex(),
        reviewer_client=make_reviewer("CHANGES_REQUIRED"),
        session_logger=fake_logger,
    )

    runner.run_planning(state)

    review_record = next(
        record
        for record in fake_logger.records
        if record["event"] == "plan_review_completed"
    )

    assert review_record["decision"] == "CHANGES_REQUIRED"
    assert review_record["status"] == "planning"


def test_run_planning_continues_when_logging_fails(state):
    fake_logger = FakeSessionLogger()
    fake_logger.should_fail = True

    runner = WorkflowRunner(
        codex_client=make_successful_codex(),
        reviewer_client=make_reviewer("APPROVED"),
        session_logger=fake_logger,
    )

    result = runner.run_planning(state)

    assert result.status == WorkflowStatus.IMPLEMENTING
    assert result.plan is not None
