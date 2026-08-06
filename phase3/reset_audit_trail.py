"""Reset the phase3 audit CSVs to a clean header-only state."""

from __future__ import annotations

import csv
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
PHASE3_DIR = REPO_ROOT / "phase3"


def reset_audit_csv(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=["timestamp", "supi", "action", "detection_source", "reason"],
        )
        writer.writeheader()


def main() -> None:
    for name in ["closed_loop_demo_history.csv", "end_to_end_demo_history.csv"]:
        path = PHASE3_DIR / name
        reset_audit_csv(path)
        print(f"Reset {path}")


if __name__ == "__main__":
    main()
