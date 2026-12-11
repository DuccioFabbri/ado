
# ADO - Agentic Development Orchestrator

Local Python application for orchestrating software development
activities through Codex SDK and an independent AI Reviewer.

## Initial scope

- CLI interface
- Codex SDK integration
- Independent Reviewer using OpenAI Responses API
- Local session logs
- Git worktree-based development workflow

## Development environment

Python 3.14+

## Installation

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
```

## Usage

```powershell
ado --version
ado check
```
