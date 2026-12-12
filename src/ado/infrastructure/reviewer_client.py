
import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from openai import OpenAI


VALID_DECISIONS = {
    "APPROVED",
    "CHANGES_REQUIRED",
    "HUMAN_DECISION_REQUIRED",
    "REJECTED",
}


REVIEWER_INSTRUCTIONS = """
You are an independent code review agent within ADO
(Agentic Development Orchestrator).

Your task is to critically evaluate the material provided.

You must:
- Verify consistency with the stated requirements.
- Identify missing requirements and scope deviations.
- Identify technical risks and architectural inconsistencies.
- Distinguish blocking issues from recommendations.
- Never implement code or modify files.
- Never invent requirements that were not provided.

Decision criteria:

APPROVED:
The proposal satisfies the requirements and has no
significant blocking issues.

CHANGES_REQUIRED:
Specific corrections are necessary before proceeding.

HUMAN_DECISION_REQUIRED:
A significant decision about requirements, scope,
architecture or trade-offs requires human intervention.

REJECTED:
The proposal is fundamentally unsuitable or unsafe.

Be objective, concise and specific.
"""


REVIEW_SCHEMA = {
    "type": "object",
    "properties": {
        "decision": {
            "type": "string",
            "enum": sorted(VALID_DECISIONS),
        },
        "summary": {
            "type": "string",
        },
        "findings": {
            "type": "array",
            "items": {"type": "string"},
        },
        "required_changes": {
            "type": "array",
            "items": {"type": "string"},
        },
    },
    "required": [
        "decision",
        "summary",
        "findings",
        "required_changes",
    ],
    "additionalProperties": False,
}


@dataclass(frozen=True)
class ReviewResult:
    decision: str
    summary: str
    findings: list[str]
    required_changes: list[str]


class ReviewerClientError(RuntimeError):
    """Error during reviewer execution or response validation."""


class ReviewerClient:

    def __init__(
        self,
        model: str,
        client: Any | None = None,
    ):
        if not model or not model.strip():
            raise ValueError("Reviewer model cannot be empty.")

        self.model = model.strip()
        self.client = client if client is not None else OpenAI()

    @classmethod
    def from_env(cls, client: Any | None = None):
        load_dotenv(dotenv_path=Path.cwd() / ".env")

        model = os.getenv("ADO_REVIEWER_MODEL")

        if not model:
            raise ValueError(
                "ADO_REVIEWER_MODEL is missing from environment."
            )

        if client is None and not os.getenv("OPENAI_API_KEY"):
            raise ValueError(
                "OPENAI_API_KEY is missing from environment."
            )

        return cls(model=model, client=client)

    def review_plan(
        self,
        requirements: str,
        plan: str,
    ) -> ReviewResult:

        if not requirements or not requirements.strip():
            raise ValueError("Requirements cannot be empty.")

        if not plan or not plan.strip():
            raise ValueError("Plan cannot be empty.")

        input_text = f"""
REQUIREMENTS:
{requirements}

PROPOSED PLAN:
{plan}
"""

        try:
            response = self.client.responses.create(
                model=self.model,
                instructions=REVIEWER_INSTRUCTIONS,
                input=input_text,
                text={
                    "format": {
                        "type": "json_schema",
                        "name": "ado_review",
                        "strict": True,
                        "schema": REVIEW_SCHEMA,
                    }
                },
            )

        except Exception as exc:
            raise ReviewerClientError(
                f"Reviewer API request failed: {exc}"
            ) from exc

        if response.status != "completed":
            raise ReviewerClientError(
                f"Reviewer returned unexpected status: "
                f"{response.status}"
            )

        output = response.output_text

        if not output:
            raise ReviewerClientError(
                "Reviewer returned an empty response."
            )

        try:
            data = json.loads(output)

        except json.JSONDecodeError as exc:
            raise ReviewerClientError(
                "Reviewer returned invalid JSON."
            ) from exc

        decision = data.get("decision")

        if decision not in VALID_DECISIONS:
            raise ReviewerClientError(
                f"Invalid reviewer decision: {decision}"
            )

        return ReviewResult(
            decision=decision,
            summary=data["summary"],
            findings=data["findings"],
            required_changes=data["required_changes"],
        )
