
from pathlib import Path

import pytest

from ado.workflow import (
    ReviewDecision,
    ReviewFeedback,
    WorkflowEngine,
    WorkflowState,
    WorkflowStatus,
)
from ado.workflow.engine import (
    MAX_REVISION_CYCLES,
    WorkflowTransitionError,
)


@pytest.fixture
def engine():
    return WorkflowEngine()


@pytest.fixture
def state():
    return WorkflowState(
        workflow_id="test-review-001",
        requirements="Implement an AttemptService",
        workspace=Path("./workspace"),
    )


def make_feedback(decision):
    return ReviewFeedback(
        decision=decision,
        summary="Review test",
        findings=[],
        required_changes=[],
    )


def move_to_plan_review(engine, state):
    engine.transition(state, WorkflowStatus.PLANNING)
    engine.transition(state, WorkflowStatus.PLAN_REVIEW)


def move_to_code_review(engine, state):
    move_to_plan_review(engine, state)
    engine.transition(state, WorkflowStatus.IMPLEMENTING)
    engine.transition(state, WorkflowStatus.TESTING)
    engine.transition(state, WorkflowStatus.CODE_REVIEW)


# PLAN REVIEW


def test_plan_approved_starts_implementation(engine, state):
    move_to_plan_review(engine, state)

    feedback = make_feedback(ReviewDecision.APPROVED)
    engine.handle_review(state, feedback)

    assert state.status == WorkflowStatus.IMPLEMENTING
    assert state.review_feedback == feedback


def test_plan_changes_required_returns_to_planning(engine, state):
    move_to_plan_review(engine, state)

    feedback = make_feedback(ReviewDecision.CHANGES_REQUIRED)
    engine.handle_review(state, feedback)

    assert state.status == WorkflowStatus.PLANNING
    assert state.plan_revision_count == 1


def test_plan_human_decision_required(engine, state):
    move_to_plan_review(engine, state)

    feedback = make_feedback(ReviewDecision.HUMAN_DECISION_REQUIRED)
    engine.handle_review(state, feedback)

    assert state.status == WorkflowStatus.HUMAN_REVIEW


def test_plan_rejected_terminates_workflow(engine, state):
    move_to_plan_review(engine, state)

    feedback = make_feedback(ReviewDecision.REJECTED)
    engine.handle_review(state, feedback)

    assert state.status == WorkflowStatus.REJECTED


# CODE REVIEW


def test_code_approved_completes_workflow(engine, state):
    move_to_code_review(engine, state)

    feedback = make_feedback(ReviewDecision.APPROVED)
    engine.handle_review(state, feedback)

    assert state.status == WorkflowStatus.COMPLETED
    assert state.review_feedback == feedback


def test_code_changes_required_starts_correction(engine, state):
    move_to_code_review(engine, state)

    feedback = make_feedback(ReviewDecision.CHANGES_REQUIRED)
    engine.handle_review(state, feedback)

    assert state.status == WorkflowStatus.CORRECTING
    assert state.code_revision_count == 1


def test_code_human_decision_required(engine, state):
    move_to_code_review(engine, state)

    feedback = make_feedback(ReviewDecision.HUMAN_DECISION_REQUIRED)
    engine.handle_review(state, feedback)

    assert state.status == WorkflowStatus.HUMAN_REVIEW


def test_code_rejected_terminates_workflow(engine, state):
    move_to_code_review(engine, state)

    feedback = make_feedback(ReviewDecision.REJECTED)
    engine.handle_review(state, feedback)

    assert state.status == WorkflowStatus.REJECTED


# REVISION LIMITS


def test_plan_revision_limit_escalates_to_human(engine, state):
    move_to_plan_review(engine, state)
    state.plan_revision_count = MAX_REVISION_CYCLES

    feedback = make_feedback(ReviewDecision.CHANGES_REQUIRED)
    engine.handle_review(state, feedback)

    assert state.status == WorkflowStatus.HUMAN_REVIEW
    assert state.plan_revision_count == MAX_REVISION_CYCLES


def test_code_revision_limit_escalates_to_human(engine, state):
    move_to_code_review(engine, state)
    state.code_revision_count = MAX_REVISION_CYCLES

    feedback = make_feedback(ReviewDecision.CHANGES_REQUIRED)
    engine.handle_review(state, feedback)

    assert state.status == WorkflowStatus.HUMAN_REVIEW
    assert state.code_revision_count == MAX_REVISION_CYCLES


def test_plan_revision_count_increments_until_limit(engine, state):
    move_to_plan_review(engine, state)

    for expected_count in range(1, MAX_REVISION_CYCLES + 1):
        feedback = make_feedback(ReviewDecision.CHANGES_REQUIRED)
        engine.handle_review(state, feedback)

        assert state.plan_revision_count == expected_count

        if expected_count < MAX_REVISION_CYCLES:
            engine.transition(state, WorkflowStatus.PLAN_REVIEW)

    assert state.status == WorkflowStatus.PLANNING

    # A further request must escalate to human review.
    engine.transition(state, WorkflowStatus.PLAN_REVIEW)
    feedback = make_feedback(ReviewDecision.CHANGES_REQUIRED)
    engine.handle_review(state, feedback)

    assert state.status == WorkflowStatus.HUMAN_REVIEW
    assert state.plan_revision_count == MAX_REVISION_CYCLES


# VALIDATION


def test_review_not_allowed_outside_review_states(engine, state):
    feedback = make_feedback(ReviewDecision.APPROVED)

    with pytest.raises(WorkflowTransitionError):
        engine.handle_review(state, feedback)

    assert state.status == WorkflowStatus.INITIALIZED


def test_invalid_feedback_type_is_rejected(engine, state):
    move_to_plan_review(engine, state)

    with pytest.raises(TypeError, match="ReviewFeedback"):
        engine.handle_review(state, "APPROVED")

    assert state.status == WorkflowStatus.PLAN_REVIEW
