
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class SessionLogger:
    """Append-only JSONL logger for ADO sessions."""

    def __init__(self, log_path: Path):
        self.log_path = Path(log_path)

    def write(self, record: dict[str, Any]) -> None:
        """Append one JSON record to the log file."""

        self.log_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            **record,
        }

        with self.log_path.open("a", encoding="utf-8") as file:
            file.write(
                json.dumps(
                    entry,
                    ensure_ascii=False,
                    default=str,
                )
                + "\n"
            )
