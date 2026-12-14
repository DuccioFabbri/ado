
from pathlib import Path
from types import SimpleNamespace

import pytest

from ado.workflow.models import WorkflowState
from ado.workflow.runner import WorkflowRunner

from ado.workflow.models import ReviewDecision, ReviewFeedback

from ado.workflow.models import WorkflowStatus
from ado.workflow.engine import WorkflowTransitionError

import json

from ado.infrastructure.test_executor import TestExecution

class FakeCodexClient:
    def __init__(self, execution):
        self.execution = execution
        self.workspace = None
        self.prompt = None

        self.implementation_calls = 0
        self.implementation_error = None
        self.implementation_status = "completed"
        self.implementation_response = "Implementation completed."

    def run_read_only(self, workspace, prompt):
        self.workspace = workspace
        self.prompt = prompt
        return self.execution

    
    def run_implementation(self, workspace, prompt):
        self.implementation_calls += 1
        self.workspace = workspace
        self.implementation_prompt = prompt

        if self.implementation_error:
            raise self.implementation_error

        return SimpleNamespace(
            status=self.implementation_status,
            response=self.implementation_response,
            duration_ms=1500,
        )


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

class FakeTestExecutor:
    def __init__(self, execution=None, error=None):
        self.execution = execution
        self.error = error
        self.calls = []

    def run(self, workspace, command, timeout_seconds):
        self.calls.append({
            "workspace": workspace,
            "command": tuple(command),
            "timeout_seconds": timeout_seconds,
        })

        if self.error:
            raise self.error

        return self.execution

class FakeGitDiffCollector:
    def __init__(self, diff="Test code diff"):
        self.diff = diff
        self.workspace = None
        self.error = None
        self.calls = 0

    def collect(self, workspace):
        self.calls += 1
        self.workspace = workspace

        if self.error:
            raise self.error

        return self.diff



class FakeReviewerClient:
    def __init__(self, result):
        self.result = result
        self.requirements = None
        self.plan = None
        self.implementation_summary = None
        self.test_results = None
        self.diff = None
        self.review_code_calls = 0

    def review_plan(self, requirements, plan):
        self.requirements = requirements
        self.plan = plan
        return self.result

    def review_code(
        self,
        requirements,
        approved_plan,
        implementation_summary,
        test_results,
        diff,
    ):
        self.review_code_calls += 1
        self.requirements = requirements
        self.plan = approved_plan
        self.implementation_summary = implementation_summary
        self.test_results = test_results
        self.diff = diff
        return self.result


@pytest.fixture
def state():
    return WorkflowState(
        workflow_id="test-runner-001",
        requirements="Implement an AttemptService",
        workspace=Path("./workspace"),
    )

@pytest.fixture
def runner():
    execution = SimpleNamespace(
        status="completed",
        response="Implementation completed.",
        duration_ms=1500,
    )

    review_result = SimpleNamespace(
        decision="APPROVED",
        summary="Plan approved.",
        findings=[],
        required_changes=[],
    )

    return WorkflowRunner(
        codex_client=FakeCodexClient(execution),
        reviewer_client=FakeReviewerClient(review_result),
    )

@pytest.fixture
def successful_test_execution():
    return TestExecution(
        command=("python", "-m", "pytest"),
        status="passed",
        returncode=0,
        stdout="10 passed in 1.2s",
        stderr="",
        duration_ms=1200,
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

    # Put the workflow in IMPLEMENTING before invoking the runner.
    runner.workflow_engine.transition(
        state,
        WorkflowStatus.PLANNING,
    )
    runner.workflow_engine.transition(
        state,
        WorkflowStatus.PLAN_REVIEW,
    )
    runner.workflow_engine.transition(
        state,
        WorkflowStatus.IMPLEMENTING,
    )

    with pytest.raises(RuntimeError, match="Planning can only start"):
        runner.run_planning(state)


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



def test_build_implementation_prompt_includes_requirements_and_plan(state):
    approved_plan = """
    1. Create AttemptService.
    2. Add attempt persistence.
    3. Add unit tests.
    """

    state.plan = approved_plan

    runner = WorkflowRunner(
        codex_client=object(),
        reviewer_client=object(),
    )

    prompt = runner._build_implementation_prompt(state)

    assert state.requirements in prompt
    assert approved_plan in prompt
    assert "approved implementation plan" in prompt.lower()
    assert "Do not commit changes" in prompt


def test_build_implementation_prompt_rejects_missing_plan(state):
    runner = WorkflowRunner(
        codex_client=object(),
        reviewer_client=object(),
    )

    with pytest.raises(RuntimeError, match="without an approved plan"):
        runner._build_implementation_prompt(state)


def test_build_implementation_prompt_rejects_empty_plan(state):
    state.plan = "   "

    runner = WorkflowRunner(
        codex_client=object(),
        reviewer_client=object(),
    )

    with pytest.raises(RuntimeError, match="without an approved plan"):
        runner._build_implementation_prompt(state)


def test_run_implementation_success(runner, state):
    state.status = WorkflowStatus.IMPLEMENTING
    state.plan = "Implement the AttemptService."

    result = runner.run_implementation(state)

    assert result is state
    assert state.status == WorkflowStatus.TESTING
    assert state.implementation_summary == "Implementation completed."
    assert runner.codex_client.implementation_calls == 1


def test_run_implementation_rejects_wrong_status(runner, state):
    state.status = WorkflowStatus.PLANNING

    with pytest.raises(RuntimeError, match="IMPLEMENTING"):
        runner.run_implementation(state)


def test_run_implementation_fails_when_codex_fails(runner, state):
    state.status = WorkflowStatus.IMPLEMENTING
    state.plan = "Implement the AttemptService."
    runner.codex_client.implementation_error = RuntimeError(
        "Codex execution failed"
    )

    result = runner.run_implementation(state)

    assert result.status == WorkflowStatus.FAILED
    assert result.failure_reason == "Codex execution failed"


def test_run_implementation_fails_on_incomplete_execution(runner, state):
    state.status = WorkflowStatus.IMPLEMENTING
    state.plan = "Implement the AttemptService."
    runner.codex_client.implementation_status = "failed"

    result = runner.run_implementation(state)

    assert result.status == WorkflowStatus.FAILED
    assert "did not complete successfully" in result.failure_reason


def test_run_implementation_fails_on_empty_response(runner, state):
    state.status = WorkflowStatus.IMPLEMENTING
    state.plan = "Implement the AttemptService."
    runner.codex_client.implementation_response = ""

    result = runner.run_implementation(state)

    assert result.status == WorkflowStatus.FAILED
    assert "empty response" in result.failure_reason

@pytest.mark.parametrize(
    "test_status, returncode",
    [
        ("passed", 0),
        ("failed", 1),
        ("timeout", None),
    ],
)
def test_run_testing_completes_for_all_test_outcomes(
    state, test_status, returncode
):
    state.status = WorkflowStatus.TESTING

    execution = TestExecution(
        command=("python", "-m", "pytest"),
        status=test_status,
        returncode=returncode,
        stdout="Test output",
        stderr="Test errors" if test_status != "passed" else "",
        duration_ms=1200,
    )

    fake_executor = FakeTestExecutor(execution=execution)

    runner = WorkflowRunner(
        codex_client=object(),
        reviewer_client=object(),
        test_executor=fake_executor,
        test_command=["python", "-m", "pytest"],
    )

    result = runner.run_testing(state)

    assert result is state
    assert state.status == WorkflowStatus.CODE_REVIEW

    stored_results = json.loads(state.test_results)

    assert stored_results["status"] == test_status
    assert stored_results["returncode"] == returncode
    assert stored_results["stdout"] == "Test output"

    assert len(fake_executor.calls) == 1
    assert fake_executor.calls[0]["command"] == (
        "python", "-m", "pytest"
    )


def test_run_testing_fails_when_process_cannot_start(state):
    state.status = WorkflowStatus.TESTING

    fake_executor = FakeTestExecutor(
        error=FileNotFoundError("pytest executable not found")
    )

    runner = WorkflowRunner(
        codex_client=object(),
        reviewer_client=object(),
        test_executor=fake_executor,
        test_command=["python", "-m", "pytest"],
    )

    result = runner.run_testing(state)

    assert result.status == WorkflowStatus.FAILED
    assert "pytest executable not found" in result.failure_reason


def test_run_testing_rejects_wrong_status(state):
    fake_executor = FakeTestExecutor()

    runner = WorkflowRunner(
        codex_client=object(),
        reviewer_client=object(),
        test_executor=fake_executor,
        test_command=["python", "-m", "pytest"],
    )

    with pytest.raises(RuntimeError, match="TESTING"):
        runner.run_testing(state)

    assert fake_executor.calls == []


def test_run_testing_requires_configured_command(state):
    state.status = WorkflowStatus.TESTING

    runner = WorkflowRunner(
        codex_client=object(),
        reviewer_client=object(),
        test_executor=FakeTestExecutor(),
    )

    with pytest.raises(RuntimeError, match="No test command configured"):
        runner.run_testing(state)

    assert state.status == WorkflowStatus.TESTING



def prepare_code_review_state(state):
    state.status = WorkflowStatus.CODE_REVIEW
    state.plan = "Approved AttemptService implementation plan."
    state.implementation_summary = "AttemptService implemented."
    state.test_results = json.dumps({
        "command": ["python", "-m", "pytest"],
        "status": "passed",
        "returncode": 0,
        "stdout": "10 passed",
        "stderr": "",
        "duration_ms": 1200,
    })


def prepare_correction_state(state):
    state.status = WorkflowStatus.CORRECTING
    state.plan = "Approved AttemptService implementation plan."
    state.implementation_summary = "Initial implementation."
    state.test_results = json.dumps({
        "status": "failed",
        "returncode": 1,
        "stdout": "2 failed",
        "stderr": "",
    })
    state.review_feedback = ReviewFeedback(
        decision=ReviewDecision.CHANGES_REQUIRED,
        summary="The implementation requires corrections.",
        findings=[
            "AttemptService does not handle duplicate attempts."
        ],
        required_changes=[
            "Add duplicate attempt validation.",
            "Add a unit test for duplicate attempts.",
        ],
    )

def test_review_code_returns_approved_feedback(state):
    prepare_code_review_state(state)

    reviewer = make_reviewer("APPROVED")
    collector = FakeGitDiffCollector("diff content")

    runner = WorkflowRunner(
        codex_client=object(),
        reviewer_client=reviewer,
        git_diff_collector=collector,
    )

    result = runner._review_code(state)

    assert result.decision == ReviewDecision.APPROVED
    assert reviewer.requirements == state.requirements
    assert reviewer.plan == state.plan
    assert reviewer.implementation_summary == state.implementation_summary
    assert reviewer.test_results == state.test_results
    assert reviewer.diff == "diff content"
    assert collector.workspace == state.workspace
    assert collector.calls == 1


@pytest.mark.parametrize(
    "decision",
    [
        "APPROVED",
        "CHANGES_REQUIRED",
        "HUMAN_DECISION_REQUIRED",
        "REJECTED",
    ],
)
def test_review_code_converts_all_decisions(state, decision):
    prepare_code_review_state(state)

    runner = WorkflowRunner(
        codex_client=object(),
        reviewer_client=make_reviewer(decision),
        git_diff_collector=FakeGitDiffCollector(),
    )

    result = runner._review_code(state)

    assert result.decision == ReviewDecision(decision)


def test_review_code_rejects_invalid_decision(state):
    prepare_code_review_state(state)

    runner = WorkflowRunner(
        codex_client=object(),
        reviewer_client=make_reviewer("UNKNOWN_DECISION"),
        git_diff_collector=FakeGitDiffCollector(),
    )

    with pytest.raises(RuntimeError, match="invalid decision"):
        runner._review_code(state)


@pytest.mark.parametrize(
    "decision, expected_status",
    [
        ("APPROVED", WorkflowStatus.COMPLETED),
        ("CHANGES_REQUIRED", WorkflowStatus.CORRECTING),
        ("HUMAN_DECISION_REQUIRED", WorkflowStatus.HUMAN_REVIEW),
        ("REJECTED", WorkflowStatus.REJECTED),
    ],
)
def test_run_code_review_handles_reviewer_decisions(
    state, decision, expected_status
):
    prepare_code_review_state(state)

    reviewer = make_reviewer(decision)

    runner = WorkflowRunner(
        codex_client=object(),
        reviewer_client=reviewer,
        git_diff_collector=FakeGitDiffCollector(),
    )

    result = runner.run_code_review(state)

    assert result is state
    assert state.status == expected_status
    assert state.review_feedback.decision == ReviewDecision(decision)
    assert reviewer.review_code_calls == 1


def test_run_code_review_handles_collector_failure(state):
    prepare_code_review_state(state)

    collector = FakeGitDiffCollector()
    collector.error = RuntimeError("Git diff unavailable")

    runner = WorkflowRunner(
        codex_client=object(),
        reviewer_client=make_reviewer("APPROVED"),
        git_diff_collector=collector,
    )

    result = runner.run_code_review(state)

    assert result.status == WorkflowStatus.FAILED
    assert "Git diff unavailable" in result.failure_reason


def test_run_code_review_handles_reviewer_failure(state):
    prepare_code_review_state(state)

    class FailingReviewerClient:
        def review_code(self, **kwargs):
            raise RuntimeError("Reviewer API unavailable")

    runner = WorkflowRunner(
        codex_client=object(),
        reviewer_client=FailingReviewerClient(),
        git_diff_collector=FakeGitDiffCollector(),
    )

    result = runner.run_code_review(state)

    assert result.status == WorkflowStatus.FAILED
    assert "Reviewer API unavailable" in result.failure_reason


def test_run_code_review_rejects_wrong_status(state):
    runner = WorkflowRunner(
        codex_client=object(),
        reviewer_client=object(),
        git_diff_collector=FakeGitDiffCollector(),
    )

    with pytest.raises(RuntimeError, match="CODE_REVIEW"):
        runner.run_code_review(state)


def test_run_code_review_logs_events(state):
    prepare_code_review_state(state)
    fake_logger = FakeSessionLogger()

    runner = WorkflowRunner(
        codex_client=object(),
        reviewer_client=make_reviewer("APPROVED"),
        session_logger=fake_logger,
        git_diff_collector=FakeGitDiffCollector(),
    )

    runner.run_code_review(state)

    events = [record["event"] for record in fake_logger.records]

    assert events == [
        "code_review_started",
        "code_review_completed",
        "workflow_transitioned",
    ]

@pytest.mark.parametrize(
    "test_status, returncode",
    [
        ("failed", 1),
        ("timeout", None),
    ],
)
def test_run_code_review_overrides_approval_when_tests_fail(
    state, test_status, returncode
):
    state.status = WorkflowStatus.CODE_REVIEW
    prepare_code_review_state(state)

    state.test_results = json.dumps({
        "status": test_status,
        "returncode": returncode,
    })

    reviewer = make_reviewer("APPROVED")

    runner = WorkflowRunner(
        codex_client=object(),
        reviewer_client=reviewer,
        git_diff_collector=FakeGitDiffCollector(),
    )

    result = runner.run_code_review(state)

    assert result.status == WorkflowStatus.CORRECTING
    assert result.code_revision_count == 1
    assert result.review_feedback.decision == ReviewDecision.CHANGES_REQUIRED
    assert any(
        "test" in item.lower()
        for item in result.review_feedback.required_changes
    )

@pytest.mark.parametrize(
    "reviewer_decision, expected_status",
    [
        ("CHANGES_REQUIRED", WorkflowStatus.CORRECTING),
        ("HUMAN_DECISION_REQUIRED", WorkflowStatus.HUMAN_REVIEW),
        ("REJECTED", WorkflowStatus.REJECTED),
    ],
)
def test_run_code_review_preserves_non_approval_decisions_when_tests_fail(
    state, reviewer_decision, expected_status
):
    state.status = WorkflowStatus.CODE_REVIEW
    prepare_code_review_state(state)

    state.test_results = json.dumps({
        "status": "failed",
        "returncode": 1,
    })

    runner = WorkflowRunner(
        codex_client=object(),
        reviewer_client=make_reviewer(reviewer_decision),
        git_diff_collector=FakeGitDiffCollector(),
    )

    result = runner.run_code_review(state)

    assert result.status == expected_status
    assert result.review_feedback.decision == ReviewDecision(
        reviewer_decision
    )


def test_build_correction_prompt_includes_reviewer_feedback(state):
    prepare_correction_state(state)

    runner = WorkflowRunner(
        codex_client=object(),
        reviewer_client=object(),
    )

    prompt = runner._build_correction_prompt(state)

    assert state.requirements in prompt
    assert state.plan in prompt
    assert state.implementation_summary in prompt
    assert "duplicate attempts" in prompt
    assert "Add a unit test" in prompt


def test_build_correction_prompt_rejects_missing_plan(state):
    prepare_correction_state(state)
    state.plan = None

    runner = WorkflowRunner(
        codex_client=object(),
        reviewer_client=object(),
    )

    with pytest.raises(RuntimeError, match="approved plan"):
        runner._build_correction_prompt(state)


def test_build_correction_prompt_rejects_missing_feedback(state):
    prepare_correction_state(state)
    state.review_feedback = None

    runner = WorkflowRunner(
        codex_client=object(),
        reviewer_client=object(),
    )

    with pytest.raises(RuntimeError, match="reviewer feedback"):
        runner._build_correction_prompt(state)


def test_run_correction_success(state):
    prepare_correction_state(state)
    fake_codex = make_successful_codex()

    runner = WorkflowRunner(
        codex_client=fake_codex,
        reviewer_client=object(),
    )

    result = runner.run_correction(state)

    assert result is state
    assert state.status == WorkflowStatus.TESTING
    assert state.implementation_summary == "Implementation completed."
    assert fake_codex.implementation_calls == 1
    assert fake_codex.workspace == state.workspace
    assert "duplicate attempts" in fake_codex.implementation_prompt
    assert "Add a unit test" in fake_codex.implementation_prompt


def test_run_correction_rejects_wrong_status(state, runner):
    with pytest.raises(RuntimeError, match="CORRECTING"):
        runner.run_correction(state)

    assert state.status == WorkflowStatus.INITIALIZED
    assert runner.codex_client.implementation_calls == 0


def test_run_correction_rejects_missing_feedback(state, runner):
    state.status = WorkflowStatus.CORRECTING

    with pytest.raises(RuntimeError, match="reviewer feedback"):
        runner.run_correction(state)

    assert state.status == WorkflowStatus.CORRECTING
    assert runner.codex_client.implementation_calls == 0


def test_run_correction_handles_codex_failure(state):
    prepare_correction_state(state)

    fake_codex = make_successful_codex()
    fake_codex.implementation_error = RuntimeError(
        "Codex correction failed"
    )

    runner = WorkflowRunner(
        codex_client=fake_codex,
        reviewer_client=object(),
    )

    result = runner.run_correction(state)

    assert result.status == WorkflowStatus.FAILED
    assert "Codex correction failed" in result.failure_reason


def test_run_correction_handles_incomplete_execution(state):
    prepare_correction_state(state)

    fake_codex = make_successful_codex()
    fake_codex.implementation_status = "failed"

    runner = WorkflowRunner(
        codex_client=fake_codex,
        reviewer_client=object(),
    )

    result = runner.run_correction(state)

    assert result.status == WorkflowStatus.FAILED
    assert "did not complete successfully" in result.failure_reason


def test_run_correction_handles_empty_response(state):
    prepare_correction_state(state)

    fake_codex = make_successful_codex()
    fake_codex.implementation_response = ""

    runner = WorkflowRunner(
        codex_client=fake_codex,
        reviewer_client=object(),
    )

    result = runner.run_correction(state)

    assert result.status == WorkflowStatus.FAILED
    assert "empty response" in result.failure_reason


def test_run_correction_logs_events(state):
    prepare_correction_state(state)
    fake_logger = FakeSessionLogger()

    runner = WorkflowRunner(
        codex_client=make_successful_codex(),
        reviewer_client=object(),
        session_logger=fake_logger,
    )

    runner.run_correction(state)

    events = [
        record["event"]
        for record in fake_logger.records
    ]

    assert events == [
        "correction_started",
        "correction_completed",
        "workflow_transitioned",
    ]

def test_run_planning_starts_from_initialized(runner, state):
    result = runner.run_planning(state)

    assert result.status in {
        WorkflowStatus.IMPLEMENTING,
        WorkflowStatus.PLANNING,
        WorkflowStatus.HUMAN_REVIEW,
        WorkflowStatus.REJECTED,
    }

def test_run_planning_repeats_from_planning(runner, state):
    state.status = WorkflowStatus.PLANNING

    result = runner.run_planning(state)

    assert result is state
    assert result.status in {
        WorkflowStatus.IMPLEMENTING,
        WorkflowStatus.PLANNING,
        WorkflowStatus.HUMAN_REVIEW,
        WorkflowStatus.REJECTED,
    }

class SequencedReviewerClient:
    def __init__(self, plan_decisions, code_decisions):
        self.plan_decisions = list(plan_decisions)
        self.code_decisions = list(code_decisions)

        self.plan_calls = 0
        self.code_calls = 0

    def _build_result(self, decision):
        changes_required = decision == "CHANGES_REQUIRED"

        return SimpleNamespace(
            decision=decision,
            summary=f"Review result: {decision}",
            findings=(
                ["Implementation requires changes."]
                if changes_required else []
            ),
            required_changes=(
                ["Apply the requested changes."]
                if changes_required else []
            ),
        )

    def review_plan(self, requirements, plan):
        self.plan_calls += 1

        decision = self.plan_decisions.pop(0)
        return self._build_result(decision)

    def review_code(
        self,
        requirements,
        approved_plan,
        implementation_summary,
        test_results,
        diff,
    ):
        self.code_calls += 1

        decision = self.code_decisions.pop(0)
        return self._build_result(decision)

def make_orchestrated_runner(
    successful_test_execution,
    plan_decisions=None,
    code_decisions=None,
    ):
    fake_codex = make_successful_codex()

    fake_reviewer = SequencedReviewerClient(
        plan_decisions=plan_decisions or ["APPROVED"],
        code_decisions=code_decisions or ["APPROVED"],
    )

    fake_test_executor = FakeTestExecutor(
        execution=successful_test_execution,
    )

    runner = WorkflowRunner(
        codex_client=fake_codex,
        reviewer_client=fake_reviewer,
        test_executor=fake_test_executor,
        test_command=("python", "-m", "pytest"),
        git_diff_collector=FakeGitDiffCollector(),
    )

    return runner, fake_codex, fake_reviewer, fake_test_executor    

def test_run_completes_workflow(
    state,
    successful_test_execution,
):
    runner, codex, reviewer, executor = make_orchestrated_runner(
        successful_test_execution,
    )

    result = runner.run(state)

    assert result is state
    assert state.status == WorkflowStatus.COMPLETED

    assert codex.implementation_calls == 1
    assert reviewer.plan_calls == 1
    assert reviewer.code_calls == 1
    assert len(executor.calls) == 1

def test_run_repeats_planning_after_changes_required(
    state,
    successful_test_execution,
):
    runner, codex, reviewer, executor = make_orchestrated_runner(
        successful_test_execution,
        plan_decisions=[
            "CHANGES_REQUIRED",
            "APPROVED",
        ],
    )

    result = runner.run(state)

    assert result.status == WorkflowStatus.COMPLETED

    assert state.plan_revision_count == 1
    assert reviewer.plan_calls == 2

    assert codex.implementation_calls == 1
    assert len(executor.calls) == 1

def test_run_repeats_implementation_after_changes_required(
    state,
    successful_test_execution,
):
    runner, codex, reviewer, executor = make_orchestrated_runner(
        successful_test_execution,
        code_decisions=[
            "CHANGES_REQUIRED",
            "APPROVED",
        ],
    )

    result = runner.run(state)

    assert result.status == WorkflowStatus.COMPLETED

    assert state.code_revision_count == 1
    assert reviewer.code_calls == 2

    # Initial implementation + one correction.
    assert codex.implementation_calls == 2

    # Initial test + test after correction.
    assert len(executor.calls) == 2

def test_run_stops_when_human_review_is_required(
    state,
    successful_test_execution,
):
    runner, codex, reviewer, executor = make_orchestrated_runner(
        successful_test_execution,
        plan_decisions=["HUMAN_DECISION_REQUIRED"],
    )

    result = runner.run(state)

    assert result.status == WorkflowStatus.HUMAN_REVIEW

    assert reviewer.plan_calls == 1
    assert codex.implementation_calls == 0
    assert len(executor.calls) == 0

def test_run_escalates_after_max_plan_revisions(
    state,
    successful_test_execution,
):
    runner, codex, reviewer, executor = make_orchestrated_runner(
        successful_test_execution,
        plan_decisions=[
            "CHANGES_REQUIRED",
            "CHANGES_REQUIRED",
            "CHANGES_REQUIRED",
            "CHANGES_REQUIRED",
        ],
    )

    result = runner.run(state)
    print(f"\nFinal status: {state.status}")
    print(f"Failure reason: {state.failure_reason}")
    print(f"Plan revisions: {state.plan_revision_count}")
    print(f"Reviewer calls: {reviewer.plan_calls}")
    print(f"Plan: {state.plan}")

    assert result.status == WorkflowStatus.HUMAN_REVIEW

    assert state.plan_revision_count == 3
    assert reviewer.plan_calls == 4

    assert codex.implementation_calls == 0
    assert len(executor.calls) == 0    