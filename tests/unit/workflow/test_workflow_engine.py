
from pathlib import Path

import pytest

from ado.workflow import (
    WorkflowEngine,
    WorkflowState,
    WorkflowStatus,
    WorkflowTransitionError,
)


@pytest.fixture
def engine():
    return WorkflowEngine()


@pytest.fixture
def state():
    return WorkflowState(
        workflow_id="test-001",
        requirements="Implement an AttemptService",
        workspace=Path("./workspace"),
    )


def test_valid_transition(engine, state):
    engine.transition(state, WorkflowStatus.PLANNING)

    assert state.status == WorkflowStatus.PLANNING


def test_valid_sequence_of_transitions(engine, state):
    engine.transition(state, WorkflowStatus.PLANNING)
    engine.transition(state, WorkflowStatus.PLAN_REVIEW)
    engine.transition(state, WorkflowStatus.IMPLEMENTING)

    assert state.status == WorkflowStatus.IMPLEMENTING


def test_invalid_transition_is_rejected(engine, state):
    with pytest.raises(WorkflowTransitionError):
        engine.transition(state, WorkflowStatus.IMPLEMENTING)

    assert state.status == WorkflowStatus.INITIALIZED


def test_failed_requires_reason(engine, state):
    with pytest.raises(ValueError, match="failure reason is required"):
        engine.transition(state, WorkflowStatus.FAILED)

    assert state.status == WorkflowStatus.INITIALIZED


def test_failed_records_reason(engine, state):
    engine.transition(
        state,
        WorkflowStatus.FAILED,
        failure_reason="Codex execution timeout",
    )

    assert state.status == WorkflowStatus.FAILED
    assert state.failure_reason == "Codex execution timeout"


def test_failed_rejects_empty_reason(engine, state):
    with pytest.raises(ValueError):
        engine.transition(
            state,
            WorkflowStatus.FAILED,
            failure_reason="  ",
        )

    assert state.status == WorkflowStatus.INITIALIZED


def test_cancelled_can_be_reached_from_active_state(engine, state):
    engine.transition(state, WorkflowStatus.PLANNING)
    engine.transition(state, WorkflowStatus.CANCELLED)

    assert state.status == WorkflowStatus.CANCELLED


def test_failure_reason_not_allowed_for_other_transitions(engine, state):
    with pytest.raises(ValueError, match="only be provided"):
        engine.transition(
            state,
            WorkflowStatus.PLANNING,
            failure_reason="Unexpected error",
        )

    assert state.status == WorkflowStatus.INITIALIZED


@pytest.mark.parametrize(
    "terminal_status",
    [
        WorkflowStatus.COMPLETED,
        WorkflowStatus.REJECTED,
        WorkflowStatus.FAILED,
        WorkflowStatus.CANCELLED,
    ],
)

def test_terminal_state_cannot_be_changed(engine, state, terminal_status):

    if terminal_status == WorkflowStatus.COMPLETED:
        transitions = [
            WorkflowStatus.PLANNING,
            WorkflowStatus.PLAN_REVIEW,
            WorkflowStatus.IMPLEMENTING,
            WorkflowStatus.TESTING,
            WorkflowStatus.CODE_REVIEW,
            WorkflowStatus.COMPLETED,
        ]

    elif terminal_status == WorkflowStatus.REJECTED:
        transitions = [
            WorkflowStatus.PLANNING,
            WorkflowStatus.PLAN_REVIEW,
            WorkflowStatus.REJECTED,
        ]

    elif terminal_status == WorkflowStatus.FAILED:
        engine.transition(
            state,
            WorkflowStatus.FAILED,
            failure_reason="Test failure",
        )
        transitions = []

    else:
        engine.transition(state, WorkflowStatus.CANCELLED)
        transitions = []

    for status in transitions:
        engine.transition(state, status)

    assert state.status == terminal_status

    with pytest.raises(WorkflowTransitionError, match="terminal state"):
        engine.transition(state, WorkflowStatus.PLANNING)

def test_human_review_can_return_to_planning(engine, state):
    engine.transition(state, WorkflowStatus.PLANNING)
    engine.transition(state, WorkflowStatus.PLAN_REVIEW)
    engine.transition(state, WorkflowStatus.HUMAN_REVIEW)
    engine.transition(state, WorkflowStatus.PLANNING)

    assert state.status == WorkflowStatus.PLANNING


def test_failed_can_be_reached_from_initialized(engine, state):
    engine.transition(
        state,
        WorkflowStatus.FAILED,
        failure_reason="Initialization error",
    )

    assert state.status == WorkflowStatus.FAILED
    assert state.failure_reason == "Initialization error"


def test_invalid_status_type_is_rejected(engine, state):
    with pytest.raises(TypeError, match="WorkflowStatus"):
        engine.transition(state, "planning")

    assert state.status == WorkflowStatus.INITIALIZED
