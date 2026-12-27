from __future__ import annotations

import argparse
import os
import re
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


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Start an ADO workflow for a project workspace."
    )
    parser.add_argument("--workspace", required=True, help="Project workspace directory.")
    parser.add_argument("--requirements", required=True, help="UTF-8 requirements file.")
    parser.add_argument("--test-timeout", type=int, default=600)
    parser.add_argument("--log-dir", help="Log directory (default: ADO_ROOT/logs/workflows).")
    parser.add_argument("--workflow-id", help="Optional workflow ID.")
    parser.add_argument(
        "--test-command",
        nargs=argparse.REMAINDER,
        required=True,
        help="Test command and arguments; must be the final option.",
    )
    return parser


def resolve_path(value: str, base: Path) -> Path:
    path = Path(value).expanduser()
    if not path.is_absolute():
        path = base / path
    return path.resolve()


def make_workflow_id(workspace: Path) -> str:
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "-", workspace.name).strip("-").lower()
    return f"ado-{slug or 'workflow'}-{datetime.now():%Y%m%d-%H%M%S}"


def main(argv: list[str] | None = None) -> int:
    invocation_dir = Path.cwd().resolve()
    parser = build_parser()
    args = parser.parse_args(argv)

    workspace = resolve_path(args.workspace, invocation_dir)
    requirements_path = resolve_path(args.requirements, invocation_dir)
    log_dir = (
        resolve_path(args.log_dir, invocation_dir)
        if args.log_dir
        else ADO_ROOT / "logs" / "workflows"
    )
    test_command = list(args.test_command)

    if not workspace.is_dir():
        parser.error(f"Workspace directory does not exist: {workspace}")
    if not requirements_path.is_file():
        parser.error(f"Requirements file does not exist: {requirements_path}")
    if args.test_timeout <= 0:
        parser.error("--test-timeout must be greater than zero.")
    if not test_command or not any(item.strip() for item in test_command):
        parser.error("A non-empty --test-command is required.")
    if not (ADO_ROOT / ".env").is_file():
        parser.error(f"ADO .env file not found: {ADO_ROOT / '.env'}")

    requirements = requirements_path.read_text(encoding="utf-8").strip()
    if not requirements:
        parser.error(f"Requirements file is empty: {requirements_path}")

    workflow_id = args.workflow_id or make_workflow_id(workspace)
    log_path = log_dir / f"{workflow_id}.jsonl"

    # ReviewerClient.from_env() loads .env from Path.cwd().
    os.chdir(ADO_ROOT)

    try:
        logger = SessionLogger(log_path)
        codex_client = CodexClient(session_logger=logger)
        reviewer_client = ReviewerClient.from_env()

        runner = WorkflowRunner(
            codex_client=codex_client,
            reviewer_client=reviewer_client,
            session_logger=logger,
            test_executor=TestExecutor(),
            test_command=test_command,
            test_timeout_seconds=args.test_timeout,
            git_diff_collector=GitDiffCollector(),
        )
        state = WorkflowState(
            workflow_id=workflow_id,
            requirements=requirements,
            workspace=workspace,
        )

        print("=" * 72)
        print("ADO WORKFLOW")
        print("=" * 72)
        print(f"Workflow:     {workflow_id}")
        print(f"Workspace:    {workspace}")
        print(f"Requirements: {requirements_path}")
        print(f"Test command: {' '.join(test_command)}")
        print(f"Test timeout: {args.test_timeout}s")
        print(f"Log:          {log_path}")
        print()

        result = runner.run(state)

        print()
        print("=" * 72)
        print("WORKFLOW RESULT")
        print("=" * 72)
        print(f"Status: {result.status.value}")
        if result.failure_reason:
            print(f"Failure: {result.failure_reason}")
        if result.review_feedback:
            print(f"Review decision: {result.review_feedback.decision.value}")
            print(f"Review summary:  {result.review_feedback.summary}")
        print(f"Log: {log_path}")

        if result.status == WorkflowStatus.COMPLETED:
            return 0
        if result.status == WorkflowStatus.HUMAN_REVIEW:
            return 2
        return 1

    except Exception as exc:
        print(f"ADO workflow launcher failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
