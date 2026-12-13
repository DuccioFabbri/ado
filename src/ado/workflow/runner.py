
from typing import Sequence

from ado.infrastructure.codex_client import CodexClient
from ado.infrastructure.reviewer_client import ReviewerClient
from ado.infrastructure.session_logger import SessionLogger
from ado.workflow.engine import WorkflowEngine
from ado.workflow.models import (
    ReviewDecision,
    ReviewFeedback,
    WorkflowState,
    WorkflowStatus,
)
import json
from collections.abc import Sequence

from ado.infrastructure.test_executor import TestExecutor

import logging

logger = logging.getLogger(__name__)

class WorkflowRunner:

    def __init__(
        self,
        codex_client: CodexClient,
        reviewer_client: ReviewerClient,
        workflow_engine: WorkflowEngine | None = None,
        session_logger: SessionLogger | None = None,
        test_executor: TestExecutor | None = None,
        test_command: Sequence[str] | None = None,
        test_timeout_seconds: int = 300,
    ):
        self.codex_client = codex_client
        self.reviewer_client = reviewer_client
        self.workflow_engine = (
            workflow_engine if workflow_engine is not None else WorkflowEngine()
        )
        self.session_logger = session_logger
        self.test_executor = (
            test_executor if test_executor is not None else TestExecutor()
        )
        self.test_command = tuple(test_command) if test_command else None
        self.test_timeout_seconds = test_timeout_seconds


    def _build_planning_prompt(self, state: WorkflowState) -> str:
        return f"""
    You are the software development planner.

    Your task is to analyze the current repository and prepare
    a detailed implementation plan.

    Requirements:
    {state.requirements}

    Instructions:
    1. Inspect the existing repository structure and relevant source files.
    2. Identify existing components that can be reused.
    3. Identify the files that need to be created or modified.
    4. Describe the proposed implementation steps in execution order.
    5. Identify relevant tests and expected test coverage.
    6. Identify potential risks, dependencies and unresolved questions.
    7. Map each requirement to the implementation steps that address it.

    Constraints:
    - Do not modify any files.
    - Do not execute implementation changes.
    - Do not install packages.
    - Do not commit or modify Git history.
    - Base the plan on the actual repository contents.

    Return a structured implementation plan.
    """


    def _build_implementation_prompt(self, state: WorkflowState) -> str:
        if not state.plan or not state.plan.strip():
            raise RuntimeError(
                "Cannot build implementation prompt without an approved plan."
            )

        return f"""
    You are the software development implementation agent.

    Your task is to implement the approved plan in the current repository.

    Original requirements:
    {state.requirements}

    Approved implementation plan:
    {state.plan}

    Instructions:
    1. Inspect the relevant repository files before making changes.
    2. Follow the approved implementation plan.
    3. Reuse existing components and conventions where appropriate.
    4. Implement the changes in the planned execution order.
    5. Add or update tests as specified in the plan.
    6. Run relevant tests and report their results.
    7. Report any deviations from the approved plan and explain why.
    8. Identify unresolved issues or limitations.

    Constraints:
    - Implement only the approved requirements and plan.
    - Do not introduce unrelated features or refactoring.
    - Do not install additional packages unless explicitly required
      by the approved plan.
    - Do not commit changes or modify Git history.
    - Do not conceal failed tests or implementation problems.

    At the end, provide a structured implementation report containing:
    - Files created or modified.
    - Summary of implemented changes.
    - Tests executed and their results.
    - Deviations from the approved plan.
    - Remaining issues or risks.
    """

    def _generate_plan(self, state: WorkflowState) -> str:
        prompt = self._build_planning_prompt(state)

        execution = self.codex_client.run_read_only(
            workspace=state.workspace,
            prompt=prompt,
        )

        if execution.status != "completed":
            raise RuntimeError(
                f"Codex planning failed with status: {execution.status}"
            )

        if not execution.response or not execution.response.strip():
            raise RuntimeError("Codex returned an empty implementation plan.")

        return execution.response.strip()


    def _review_plan(
        self,
        state: WorkflowState,
        plan: str,
    ) -> ReviewFeedback:

        result = self.reviewer_client.review_plan(
            requirements=state.requirements,
            plan=plan,
        )

        try:
            decision = ReviewDecision(result.decision)
        except ValueError as exc:
            raise RuntimeError(
                f"Reviewer returned an invalid decision: {result.decision}"
            ) from exc

        return ReviewFeedback(
            decision=decision,
            summary=result.summary,
            findings=result.findings,
            required_changes=result.required_changes,
        )

    def _log(self, event: str, state: WorkflowState, **details) -> None:
        if self.session_logger is None:
            return

        record = {
            "workflow_id": state.workflow_id,
            "component": "WorkflowRunner",
            "event": event,
            "status": state.status.value,
            **details,
        }

        try:
            self.session_logger.write(record)
        except Exception:
            logger.exception(
                "Failed to write workflow event '%s' for workflow '%s'",
                event,
                state.workflow_id,
            )


    def run_planning(self, state: WorkflowState) -> WorkflowState:
        """Execute one planning and review cycle."""

        # Start planning.
        self.workflow_engine.transition(
            state,
            WorkflowStatus.PLANNING,
        )
        self._log("planning_started", state)

        # Generate the implementation plan.
        try:
            plan = self._generate_plan(state)
        except Exception as exc:
            self.workflow_engine.transition(
                state,
                WorkflowStatus.FAILED,
                failure_reason=f"Planning failed: {exc}",
            )
            self._log(
                "planning_failed",
                state,
                error=str(exc),
            )
            return state

        state.plan = plan
        self._log(
            "plan_generated",
            state,
            plan_length=len(plan),
        )

        # Move to plan review.
        self.workflow_engine.transition(
            state,
            WorkflowStatus.PLAN_REVIEW,
        )
        self._log("plan_review_started", state)
        

        # Request independent review.
        try:
            feedback = self._review_plan(state, plan)
        except Exception as exc:
            self.workflow_engine.transition(
                state,
                WorkflowStatus.FAILED,
                failure_reason=f"Plan review failed: {exc}",
            )
            self._log(
                "plan_review_failed",
                state,
                error=str(exc),
            )
            return state

        # Apply the review decision.
        previous_status = state.status

        self.workflow_engine.handle_review(state, feedback)

        self._log(
            "plan_review_completed",
            state,
            decision=feedback.decision.value,
            summary=feedback.summary,
            findings=feedback.findings,
            required_changes=feedback.required_changes,
        )

        self._log(
            "workflow_transitioned",
            state,
            from_status=previous_status.value,
            to_status=state.status.value,
        )
        
        return state


    def run_implementation(self, state: WorkflowState) -> WorkflowState:
        if state.status != WorkflowStatus.IMPLEMENTING:
            raise RuntimeError(
                "Implementation can only start from IMPLEMENTING status. "
                f"Current status: {state.status.value}"
            )

        self._log("implementation_started", state)

        try:
            prompt = self._build_implementation_prompt(state)

            execution = self.codex_client.run_implementation(
                workspace=state.workspace,
                prompt=prompt,
            )

            if execution.status != "completed":
                raise RuntimeError(
                    "Codex implementation did not complete successfully. "
                    f"Status: {execution.status}"
                )

            if not execution.response or not execution.response.strip():
                raise RuntimeError(
                    "Codex implementation returned an empty response."
                )

            state.implementation_summary = execution.response.strip()

            self._log(
                "implementation_completed",
                state,
                duration_ms=execution.duration_ms,
            )

            previous_status = state.status

            self.workflow_engine.transition(
                state,
                WorkflowStatus.TESTING,
            )

            self._log(
                "workflow_transitioned",
                state,
                from_status=previous_status.value,
                to_status=state.status.value,
            )

            return state

        except Exception as exc:
            previous_status = state.status

            self.workflow_engine.transition(
                state,
                WorkflowStatus.FAILED,
                failure_reason=str(exc),
            )

            self._log(
                "implementation_failed",
                state,
                from_status=previous_status.value,
                error=str(exc),
            )

            return state

    def run_testing(self, state: WorkflowState) -> WorkflowState:
        """Execute the configured test command."""

        if state.status != WorkflowStatus.TESTING:
            raise RuntimeError(
                "Testing can only start from TESTING status. "
                f"Current status: {state.status.value}"
            )

        if self.test_command is None:
            raise RuntimeError(
                "No test command configured for this workflow."
            )

        self._log(
            "testing_started",
            state,
            command=list(self.test_command),
            timeout_seconds=self.test_timeout_seconds,
        )

        try:
            execution = self.test_executor.run(
                workspace=state.workspace,
                command=self.test_command,
                timeout_seconds=self.test_timeout_seconds,
            )

            # Store the complete execution result for the Reviewer.
            state.test_results = json.dumps(
                {
                    "command": list(execution.command),
                    "status": execution.status,
                    "returncode": execution.returncode,
                    "stdout": execution.stdout,
                    "stderr": execution.stderr,
                    "duration_ms": execution.duration_ms,
                },
                ensure_ascii=False,
                indent=2,
            )

            self._log(
                "testing_completed",
                state,
                command=list(execution.command),
                test_status=execution.status,
                returncode=execution.returncode,
                duration_ms=execution.duration_ms,
                stdout_length=len(execution.stdout),
                stderr_length=len(execution.stderr),
            )

            # A failed test or timeout is still a reviewable result.
            previous_status = state.status

            self.workflow_engine.transition(
                state,
                WorkflowStatus.CODE_REVIEW,
            )

            self._log(
                "workflow_transitioned",
                state,
                from_status=previous_status.value,
                to_status=state.status.value,
            )

            return state

        except Exception as exc:
            previous_status = state.status

            self.workflow_engine.transition(
                state,
                WorkflowStatus.FAILED,
                failure_reason=f"Test execution failed: {exc}",
            )

            self._log(
                "testing_failed",
                state,
                from_status=previous_status.value,
                error=str(exc),
            )

            return state
