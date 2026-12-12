
from ado.workflow.models import WorkflowState, WorkflowStatus
from ado.workflow.models import (
    ReviewDecision,
    ReviewFeedback,
    WorkflowState,
    WorkflowStatus,
)

MAX_REVISION_CYCLES = 3

class WorkflowTransitionError(RuntimeError):
    """Raised when a workflow transition is not allowed."""


TERMINAL_STATES = {
    WorkflowStatus.COMPLETED,
    WorkflowStatus.REJECTED,
    WorkflowStatus.FAILED,
    WorkflowStatus.CANCELLED,
}


ALLOWED_TRANSITIONS = {
    WorkflowStatus.INITIALIZED: {
        WorkflowStatus.PLANNING,
    },
    WorkflowStatus.PLANNING: {
        WorkflowStatus.PLAN_REVIEW,
    },
    WorkflowStatus.PLAN_REVIEW: {
        WorkflowStatus.PLANNING,
        WorkflowStatus.IMPLEMENTING,
        WorkflowStatus.HUMAN_REVIEW,
        WorkflowStatus.REJECTED,
    },
    WorkflowStatus.IMPLEMENTING: {
        WorkflowStatus.TESTING,
    },
    WorkflowStatus.TESTING: {
        WorkflowStatus.CODE_REVIEW,
    },
    WorkflowStatus.CODE_REVIEW: {
        WorkflowStatus.CORRECTING,
        WorkflowStatus.HUMAN_REVIEW,
        WorkflowStatus.COMPLETED,
        WorkflowStatus.REJECTED,
    },
    WorkflowStatus.CORRECTING: {
        WorkflowStatus.TESTING,
    },
    WorkflowStatus.HUMAN_REVIEW: {
        WorkflowStatus.PLANNING,
        WorkflowStatus.IMPLEMENTING,
        WorkflowStatus.CORRECTING,
        WorkflowStatus.COMPLETED,
        WorkflowStatus.REJECTED,
    },
}


class WorkflowEngine:

 
    def transition(
        self,
        state: WorkflowState,
        new_status: WorkflowStatus,
        failure_reason: str | None = None,
    ) -> None:

        current_status = state.status

        # 1. Validate the requested status.
        if not isinstance(new_status, WorkflowStatus):
            raise TypeError(
                f"new_status must be a WorkflowStatus, got {type(new_status).__name__}."
            )

        # 2. Terminal states cannot be changed.
        if current_status in TERMINAL_STATES:
            raise WorkflowTransitionError(
                f"Workflow is already in terminal state: {current_status.value}"
            )

        # 3. FAILED requires a non-empty reason.
        if new_status == WorkflowStatus.FAILED:
            if not failure_reason or not failure_reason.strip():
                raise ValueError(
                    "A failure reason is required when entering FAILED."
                )

        # 4. failure_reason is only valid for FAILED.
        elif failure_reason is not None:
            raise ValueError(
                "failure_reason can only be provided when entering FAILED."
            )

        # 5. FAILED and CANCELLED are allowed from any non-terminal state.
        if new_status not in {
            WorkflowStatus.FAILED,
            WorkflowStatus.CANCELLED,
        }:
            allowed = ALLOWED_TRANSITIONS.get(current_status, set())

            if new_status not in allowed:
                raise WorkflowTransitionError(
                    f"Transition not allowed: "
                    f"{current_status.value} -> {new_status.value}"
                )

        # 6. Update the state only after all validations succeed.
        if new_status == WorkflowStatus.FAILED:
            state.failure_reason = failure_reason.strip()

        state.status = new_status


    def handle_review(
        self,
        state: WorkflowState,
        feedback: ReviewFeedback,
    ) -> None:
        """Apply reviewer feedback and determine the next workflow state."""

        if state.status not in {
            WorkflowStatus.PLAN_REVIEW,
            WorkflowStatus.CODE_REVIEW,
        }:
            raise WorkflowTransitionError(
                f"Review cannot be handled in state: {state.status.value}"
            )

        if not isinstance(feedback, ReviewFeedback):
            raise TypeError("feedback must be a ReviewFeedback instance.")

        is_plan_review = state.status == WorkflowStatus.PLAN_REVIEW

        if feedback.decision == ReviewDecision.APPROVED:
            next_status = (
                WorkflowStatus.IMPLEMENTING
                if is_plan_review
                else WorkflowStatus.COMPLETED
            )

        elif feedback.decision == ReviewDecision.CHANGES_REQUIRED:
            revision_count = (
                state.plan_revision_count
                if is_plan_review
                else state.code_revision_count
            )

            if revision_count >= MAX_REVISION_CYCLES:
                next_status = WorkflowStatus.HUMAN_REVIEW
            else:
                next_status = (
                    WorkflowStatus.PLANNING
                    if is_plan_review
                    else WorkflowStatus.CORRECTING
                )

                if is_plan_review:
                    state.plan_revision_count += 1
                else:
                    state.code_revision_count += 1

        elif feedback.decision == ReviewDecision.HUMAN_DECISION_REQUIRED:
            next_status = WorkflowStatus.HUMAN_REVIEW

        elif feedback.decision == ReviewDecision.REJECTED:
            next_status = WorkflowStatus.REJECTED

        else:
            raise ValueError(
                f"Unsupported review decision: {feedback.decision}"
            )

        self.transition(state, next_status)
        state.review_feedback = feedback
