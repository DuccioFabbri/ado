
import argparse
import platform
from importlib.metadata import version

from ado import __version__


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ado",
        description="Agentic Development Orchestrator"
    )

    parser.add_argument(
        "--version",
        action="version",
        version=f"ADO {__version__}"
    )

    subparsers = parser.add_subparsers(dest="command")

    subparsers.add_parser(
        "check",
        help="Verifica l'ambiente di esecuzione"
    )

    return parser


def run_check() -> None:
    print("ADO - Environment check")
    print("-----------------------")
    print(f"Python: {platform.python_version()}")
    print(f"Codex SDK: {version('openai-codex')}")
    print(f"OpenAI SDK: {version('openai')}")
    print(f"python-dotenv: {version('python-dotenv')}")
    print("Environment OK")


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if args.command == "check":
        run_check()
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
