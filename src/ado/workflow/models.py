
from dataclasses import dataclass
from enum import Enum
from pathlib import Path


class WorkflowStatus(str, Enum):
    INITIALIZED = "initialized"
    PLANNING = "planning"
    PLAN_REVIEW = "plan_review"
    IMPLEMENTING = "implementing"
    TESTING = "testing"
    CODE_REVIEW = "code_review"
    CORRECTING = "correcting"
    HUMAN_REVIEW = "human_review"
    COMPLETED = "completed"
    REJECTED = "rejected"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ReviewDecision(str, Enum):
    APPROVED = "APPROVED"
    CHANGES_REQUIRED = "CHANGES_REQUIRED"
    HUMAN_DECISION_REQUIRED = "HUMAN_DECISION_REQUIRED"
    REJECTED = "REJECTED"


@dataclass(frozen=True)
class ReviewFeedback:
    decision: ReviewDecision
    summary: str
    findings: list[str]
    required_changes: list[str]


@dataclass
class WorkflowState:
    workflow_id: str
    requirements: str
    workspace: Path

    status: WorkflowStatus = WorkflowStatus.INITIALIZED

    plan: str | None = None
    review_feedback: ReviewFeedback | None = None

    plan_revision_count: int = 0
    code_revision_count: int = 0

    implementation_summary: str | None = None
    test_results: str | None = None

    failure_reason: str | None = None


@dataclass(frozen=True)
class WorkflowResult:
    workflow_id: str
    status: WorkflowStatus
    summary: str
    final_report: str | None = None
    suggested_commit_message: str | None = None
