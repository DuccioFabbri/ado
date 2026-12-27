
import os
import sys
from datetime import datetime
from pathlib import Path

from ado.infrastructure.codex_client import CodexClient
from ado.infrastructure.git_diff_collector import GitDiffCollector
from ado.infrastructure.reviewer_client import ReviewerClient
from ado.infrastructure.session_logger import SessionLogger
from ado.infrastructure.test_executor import TestExecutor
from ado.workflow.models import WorkflowState, WorkflowStatus
from ado.workflow.runner import WorkflowRunner


ADO_ROOT = Path(__file__).resolve().parents[1]

WORKSPACE = Path(
     r"D:\Documenti\chatgpt\bash-trainer-phase8"
)

TEST_PYTHON = (
    WORKSPACE / ".venv" / "Scripts" / "python.exe"
)



REQUIREMENTS = """
Implement Phase 8 of the Bash Trainer project:
Streamlit UI MVP.

PROJECT CONTEXT

Bash Trainer is a personal, local-only application for
learning Bash through repeatable exercises.

Phases 0-7 are implemented and merged into main.
The current test suite baseline is:
237 passed, 1 skipped.

The assigned workspace is a dedicated Phase 8 worktree.

Read the approved architecture, existing source code,
tests, README and dependency files before planning.

Treat the approved architecture and existing
implementation as authoritative.

The project owner prioritizes simplicity, usability
and predictable behavior over unnecessary complexity.

This is a personal local application, not a public
or multi-user service.

MAIN OBJECTIVE

Implement the Streamlit user interface MVP in:

src/bash_trainer/presentation/streamlit/

The UI must allow a user to select an exercise,
start and use a Bash terminal, submit an exercise,
receive feedback, correct a failed attempt, consult
the solution and abandon an attempt.

The implementation must integrate with the existing
application services and Phase 7 terminal adapter.

Do not reimplement existing domain or application
logic in the presentation layer.

APPROVED ARCHITECTURE

Respect these boundaries:

- Streamlit handles presentation and user interaction.
- FastAPI and Streamlit remain separate processes.
- FastAPI provides the local backend and terminal
  transport responsibilities defined by the architecture.
- Application services own exercise and attempt
  operations and lifecycle transitions.
- AttemptService remains the only owner of attempt
  lifecycle transitions.
- Docker Session Manager owns container operations.
- Exercise Evaluator determines evaluation results.
- Feedback Engine provides exercise feedback.
- SQLite repositories own persistence.
- Streamlit must not access Docker or SQLite directly.
- The terminal is provided through the existing
  xterm.js component and Phase 7 WebSocket adapter.

Use the existing architecture and contracts to determine
the appropriate integration between Streamlit, FastAPI
and application services.

Do not introduce a second implementation of an existing
service or duplicate lifecycle logic in the UI.

FUNCTIONAL REQUIREMENTS

1. Exercise selection

- Display the available enabled exercises.
- Allow selection of the exercise mode:
  sequential or random.
- Display relevant exercise information and instructions.
- Handle an empty or unavailable exercise catalog
  with a clear message.
- Do not display invalid or disabled exercises as
  selectable exercises.

2. Start an attempt

- Allow the user to start the selected exercise.
- Display the exercise instructions and terminal.
- Use the existing AttemptService to start the attempt.
- Do not create or manage Docker containers directly
  from Streamlit.
- Prevent accidental duplicate submissions or
  duplicate attempt starts from the UI.

3. Terminal

- Integrate the existing xterm.js terminal component.
- Connect to the existing Phase 7 FastAPI WebSocket
  endpoint.
- Preserve terminal input, output, resize and Ctrl+C
  behavior.
- Do not record terminal commands or transcripts.
- Do not implement terminal reconnect or session resume.
- Handle terminal connection errors with a clear
  message and a usable recovery path.

4. Exercise submission

- Provide a clear submission action.
- Invoke the existing application service responsible
  for evaluating and submitting the attempt.
- Support the evaluation modes already implemented:
  self_assessment, user_input and automatic.
- Do not duplicate evaluation rules in Streamlit.

5. FAILED result

- Display the feedback returned by the existing
  Feedback Engine.
- Keep the attempt and terminal active.
- Allow the user to correct the exercise and submit
  again.
- Do not create a new attempt after a FAILED result.

6. SUCCESS result

- Display the success feedback.
- Clearly indicate that the exercise is completed.
- Reflect the terminal attempt state returned by
  the application services.
- Do not allow further submissions for a completed
  attempt.

7. Solution

- Provide an action to consult the exercise solution.
- Use the existing application service.
- Display the solution clearly.
- Consulting the solution must not incorrectly change
  the attempt outcome or lifecycle state.

8. Abandon

- Provide an explicit abandon action.
- Invoke AttemptService.
- Display the resulting state and confirmation.
- Do not implement lifecycle transitions directly
  in Streamlit.

9. Browser and terminal closure

- Preserve the Phase 7 pagehide and WebSocket
  disconnection behavior.
- A browser tab closure must result in the existing
  best-effort abandonment behavior.
- Do not implement reconnect or restoration of
  a previous terminal session.

10. Application errors

- Show understandable error messages when the backend
  is unavailable or an operation fails.
- Avoid exposing stack traces or internal details
  in the normal UI.
- Do not silently report success when an operation
  has failed.
- Allow the user to recover by restarting the
  application when appropriate.

USER INTERFACE

Create a simple and functional interface.

Prioritize:
- clear exercise selection;
- readable instructions;
- a sufficiently large terminal area;
- clearly identifiable Submit, Solution and Abandon
  actions;
- immediately understandable evaluation feedback;
- clear indication of the current attempt state.

Avoid unnecessary dashboards, charts, gamification,
animations or complex navigation.

The interface must remain usable on a normal desktop
browser.

Do not introduce a design system or additional
frontend framework.

APPLICATION STARTUP

Implement only the startup and launch integration
strictly necessary for Phase 8.

The Streamlit and FastAPI applications must remain
separate processes.

Provide clear local startup instructions for both
processes, including their required startup order
if applicable.

Do not implement a Windows service, background
service manager or complex process supervisor.

TESTING REQUIREMENTS

Preserve all existing tests.

Add appropriate tests for the Streamlit interface
using Streamlit AppTest where practical.

Add browser-level acceptance tests only where needed
to verify behavior that AppTest cannot adequately test.

Verify at least these essential user journeys:

1. Load the exercise catalog.
2. Select a mode and an exercise.
3. Start an attempt.
4. Display and connect the terminal.
5. Submit an incorrect solution.
6. Receive FAILED feedback.
7. Correct the solution and submit again.
8. Receive SUCCESS feedback.
9. Consult the solution.
10. Abandon an active attempt.
11. Handle backend or terminal connection errors.
12. Handle browser tab closure using the existing
    Phase 7 behavior.

Use fake services or controlled test dependencies
where appropriate.

Do not require a real Docker Engine for ordinary
Streamlit unit tests.

Do not introduce destructive operations on real
containers during tests.

Run the complete existing and new test suite.

SCOPE RESTRICTIONS

Implement Phase 8 only.

Do not:
- modify domain logic unless strictly necessary;
- redesign AttemptService or Recovery;
- redesign Docker Session Manager;
- modify the approved evaluation rules;
- modify the Phase 7 terminal adapter unless a
  strictly necessary integration defect is identified;
- implement historical dashboards or advanced statistics;
- implement Phase 9;
- add multi-user authentication or authorization;
- introduce cloud services or external dependencies;
- introduce unnecessary abstractions or frameworks;
- modify the terminal POC;
- perform unrelated refactoring;
- modify ADO itself.

Keep the application local-only.

Keep the existing single-user and single-active-attempt
assumptions.

Do not introduce new dependencies without a concrete
technical justification.

Do not modify .env files or inspect secrets.

Do not commit changes or modify Git history.

Do not modify files outside the assigned workspace.

PROJECT OWNER ACCEPTED LIMITATIONS

The project owner has explicitly prioritized simplicity.

The following are acceptable:
- losing noncritical data after an application crash;
- repeating an exercise;
- losing information about an exercise completion;
- restarting the application to recover from an error;
- not restoring a previous terminal session.

Do not introduce elaborate recovery mechanisms,
distributed coordination, persistent browser sessions
or enterprise-grade operational controls.

Existing essential protections must remain in place,
including local-only binding, terminal token validation,
Origin validation, attempt isolation, Docker ownership
checks and the absence of terminal transcript logging.

OUTCOME-BASED REVIEW POLICY

Apply this policy to both Planning Review and Code Review.

GENERAL PRINCIPLE

APPROVE BY DEFAULT.

The Reviewer evaluates whether the proposed plan or
implementation achieves the approved objective without
introducing significant problems.

The purpose of review is to protect functional quality
and prevent harmful changes, not to enforce architectural
perfection or maximize the number of findings.

A solution does not need to be perfect to be accepted.

Prefer simple, working and adequately tested solutions
over theoretically more complete solutions that introduce
unnecessary complexity.

BLOCKING FINDINGS

Request changes only when there is concrete evidence
of one or more of the following:

1. The solution does not achieve the approved objective.
2. An essential requirement is missing or incorrect.
3. Existing essential functionality has regressed.
4. There is a realistic risk of significant data loss,
   corruption or damage.
5. The implementation interferes with resources or
   applications outside the authorized scope.
6. The application is unusable in normal operation.
7. A relevant test demonstrates one of the above.

Every blocking finding must identify:
- the specific problem;
- the affected requirement or expected behavior;
- the available evidence;
- the practical impact;
- why the problem prevents acceptance.

Theoretical possibilities, implementation preferences
and recommendations are not sufficient evidence.

NON-BLOCKING FINDINGS

The following are non-blocking unless concrete evidence
demonstrates significant impact:

- naming, formatting and code style preferences;
- alternative implementation approaches;
- minor duplication;
- optional refactoring or abstractions;
- theoretical security or concurrency concerns;
- minor edge cases;
- optional logging or diagnostics;
- additional nonessential tests;
- missing historical snapshots or incomplete
  development traceability;
- minor deviations that do not affect the objective
  or essential functionality.

These may be reported as recommendations but must not
cause CHANGES_REQUIRED.

ACCEPTED LIMITATIONS

Respect all project owner accepted limitations.

Do not request changes to address them.

Do not reopen previously accepted limitations unless
new evidence demonstrates a material regression.

PLANNING REVIEW

Evaluate only:

- coverage of essential requirements;
- consistency with approved architecture;
- reuse of existing services and components;
- feasibility of the proposed approach;
- absence of evident high-impact design problems.

Do not require exhaustive implementation details,
state machines, threat models, failure scenarios,
additional abstractions or theoretical completeness.

Allow Codex reasonable autonomy over implementation
details.

Approve a reasonable and feasible plan when no
blocking issue is demonstrated.

CODE REVIEW

Evaluate the actual implementation against the approved
objective and essential requirements.

Prioritize:
- functional behavior;
- essential user journeys;
- regression of existing functionality;
- relevant test results;
- significant practical risks.

Passing relevant tests are strong evidence of correctness.

Do not reject an implementation because of:
- optional tests not implemented;
- minor edge cases;
- accepted limitations;
- environment-dependent skipped tests;
- preferred alternative implementations;
- theoretical improvements that do not materially
  affect the application.

TEST EVALUATION

Distinguish between:

A. Actual application defects.
B. Environment or dependency problems.
C. Noncritical or unavailable tests.

Environment problems must be reported with their
specific cause. Do not request application code changes
to solve an environment problem.

A test that cannot execute is not a PASS, but it is
not automatically evidence of an application defect.

Report passed, failed, skipped and unavailable tests
separately.

SCOPE AND REPOSITORY EVALUATION

Evaluate the current implementation against the approved
requirements and final state.

Do not require:
- a trusted pre-task snapshot;
- historical reconstruction;
- a task-only Git diff;
- commit traceability for uncommitted changes.

The assigned worktree may legitimately contain all
changes for this phase.

Do not flag existing or approved functionality merely
because it appears in the current diff.

FINDINGS AND CORRECTION CYCLES

Classify every finding as blocking or non-blocking.

Only blocking findings justify CHANGES_REQUIRED.

Allow at most one automatic correction cycle for
blocking findings.

After correction:
- verify whether the original blocking issue is resolved;
- do not reopen resolved issues without evidence
  of regression;
- do not introduce unrelated requirements;
- do not promote non-blocking findings to blocking
  without new evidence.

If no blocking findings remain, approve.

HUMAN REVIEW

Reserve HUMAN_REVIEW for:
- major requirements decisions;
- architecture changes outside delegated authority;
- concrete serious risks;
- genuine material ambiguity.

Do not require human review for ordinary implementation
choices, optional improvements, minor test limitations,
missing snapshots, theoretical risks or accepted
limitations.

REQUIRED REVIEW OUTPUT

Every review must report:

1. Decision: APPROVED or CHANGES_REQUIRED.
2. Objective achievement.
3. Essential requirements coverage.
4. Test results.
5. Blocking findings.
6. Non-blocking findings.
7. Rationale.

If no blocking findings exist, the decision must be
APPROVED.

FINAL ACCEPTANCE PRINCIPLE

If the objective is achieved, essential functionality
is preserved, relevant tests pass and no significant
problems are demonstrated, APPROVE the implementation.

The Reviewer protects quality and usability.
It must not obstruct development with theoretical
improvements or unnecessary demands.

WORKFLOW INSTRUCTIONS

First inspect the repository, documentation and tests.

Produce a concise implementation plan and wait for
Planning Review before implementing.

After plan approval:
- implement Phase 8;
- run relevant tests;
- run the complete test suite;
- address concrete blocking failures;
- perform Code Review under the policy above.

Do not continue automatic correction cycles beyond
the permitted limit.

If a material ambiguity cannot be resolved from the
approved architecture or existing implementation,
request human clarification instead of inventing
new requirements.

At completion, report:
- files created or modified;
- main UI features implemented;
- integration points with existing services;
- tests executed and exact results;
- remaining accepted limitations;
- startup instructions for local use.

Do not commit or merge.
"""

def main() -> int:
    os.chdir(ADO_ROOT)

    if not WORKSPACE.is_dir():
        raise FileNotFoundError(
            f"Workspace not found: {WORKSPACE}"
        )

    if not TEST_PYTHON.is_file():
        raise FileNotFoundError(
            f"Test Python not found: {TEST_PYTHON}"
        )

    if not (ADO_ROOT / ".env").is_file():
        raise FileNotFoundError(
            "ADO .env file not found."
        )

    workflow_id = (
        "bash-trainer-phase8-"
        + datetime.now().strftime("%Y%m%d-%H%M%S")
    )

    logger = SessionLogger(
        ADO_ROOT / "logs" / "e2e" / f"{workflow_id}.jsonl"
    )

    codex_client = CodexClient(
        session_logger=logger
    )

    reviewer_client = ReviewerClient.from_env()

    runner = WorkflowRunner(
        codex_client=codex_client,
        reviewer_client=reviewer_client,
        workflow_engine=None,
        session_logger=logger,
        test_executor=TestExecutor(),
        test_command=[
            str(TEST_PYTHON),
            "-m",
            "pytest",
            "-v",
        ],
        test_timeout_seconds=600,
        git_diff_collector=GitDiffCollector(),
    )

    state = WorkflowState(
        workflow_id=workflow_id,
        requirements=REQUIREMENTS,
        workspace=WORKSPACE,
    )

    print("=" * 60)
    print("ADO END-TO-END TEST")
    print("=" * 60)
    print(f"Workflow: {workflow_id}")
    print(f"Workspace: {WORKSPACE}")
    print(f"Test Python: {TEST_PYTHON}")
    print()

    result = runner.run(state)

    print()
    print("=" * 60)
    print("WORKFLOW RESULT")
    print("=" * 60)
    print(f"Status: {result.status.value}")

    if result.failure_reason:
        print(f"Failure: {result.failure_reason}")

    if result.review_feedback:
        print(
            "Last review decision: "
            f"{result.review_feedback.decision.value}"
        )
        print(
            "Review summary: "
            f"{result.review_feedback.summary}"
        )

    print(f"Log: {logger.log_path}")

    if result.status == WorkflowStatus.COMPLETED:
        return 0

    if result.status == WorkflowStatus.HUMAN_REVIEW:
        return 2

    return 1


if __name__ == "__main__":
    sys.exit(main())
