
import json
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from ado.infrastructure.reviewer_client import (
    ReviewerClient,
    ReviewerClientError,
    ReviewResult,
)


MODEL = "gpt-6.2-sol"

VALID_REVIEW = {
    "decision": "APPROVED",
    "summary": "The proposed plan satisfies the requirements.",
    "findings": ["All requirements are covered."],
    "required_changes": [],
}


def make_response(status="completed", output=None):
    if output is None:
        output = json.dumps(VALID_REVIEW)

    return SimpleNamespace(
        status=status,
        output_text=output,
    )


def make_client(response=None):
    mock_api = MagicMock()
    mock_api.responses.create.return_value = response or make_response()

    reviewer = ReviewerClient(
        model=MODEL,
        client=mock_api,
    )

    return reviewer, mock_api


def test_review_plan_returns_review_result():
    reviewer, mock_api = make_client()

    result = reviewer.review_plan(
        requirements="Implement a login function.",
        plan="Create a login service and unit tests.",
    )

    assert isinstance(result, ReviewResult)
    assert result.decision == "APPROVED"
    assert result.summary == VALID_REVIEW["summary"]
    assert result.findings == VALID_REVIEW["findings"]
    assert result.required_changes == []

    mock_api.responses.create.assert_called_once()


def test_review_plan_sends_correct_model_and_schema():
    reviewer, mock_api = make_client()

    reviewer.review_plan(
        requirements="Requirement A",
        plan="Implementation plan A",
    )

    kwargs = mock_api.responses.create.call_args.kwargs

    assert kwargs["model"] == MODEL
    assert kwargs["text"]["format"]["type"] == "json_schema"
    assert kwargs["text"]["format"]["strict"] is True


def test_review_plan_rejects_empty_requirements():
    reviewer, mock_api = make_client()

    with pytest.raises(ValueError, match="Requirements"):
        reviewer.review_plan("", "A valid plan")

    mock_api.responses.create.assert_not_called()


def test_review_plan_rejects_empty_plan():
    reviewer, mock_api = make_client()

    with pytest.raises(ValueError, match="Plan"):
        reviewer.review_plan("Valid requirements", " ")

    mock_api.responses.create.assert_not_called()


def test_review_plan_rejects_unexpected_status():
    reviewer, _ = make_client(
        response=make_response(status="in_progress")
    )

    with pytest.raises(ReviewerClientError, match="unexpected status"):
        reviewer.review_plan("Requirements", "Plan")


def test_review_plan_rejects_invalid_json():
    reviewer, _ = make_client(
        response=make_response(output="This is not JSON")
    )

    with pytest.raises(ReviewerClientError, match="invalid JSON"):
        reviewer.review_plan("Requirements", "Plan")


def test_review_plan_rejects_invalid_decision():
    invalid_review = VALID_REVIEW.copy()
    invalid_review["decision"] = "MAYBE"

    reviewer, _ = make_client(
        response=make_response(output=json.dumps(invalid_review))
    )

    with pytest.raises(ReviewerClientError, match="Invalid reviewer decision"):
        reviewer.review_plan("Requirements", "Plan")


def test_review_plan_wraps_api_errors():
    reviewer, mock_api = make_client()

    mock_api.responses.create.side_effect = RuntimeError(
        "Simulated API failure"
    )

    with pytest.raises(ReviewerClientError, match="API request failed"):
        reviewer.review_plan("Requirements", "Plan")


def test_reviewer_rejects_empty_model():
    with pytest.raises(ValueError, match="model cannot be empty"):
        ReviewerClient(model=" ")
