#!/usr/bin/env python3
"""Small, deterministic verification entry point for the NWDAF security project.

This script intentionally checks the live proof path and the real tester/closed-loop
integration path without requiring a full Docker stack to be running. It is meant to
provide a clear red/green signal for the repository's final proof gate.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TESTER_DIR = ROOT / "tester"


def run(cmd: list[str], cwd: Path) -> int:
    print(f"[verify] $ {' '.join(cmd)}")
    env = os.environ.copy()
    env["PYTHONPATH"] = str(TESTER_DIR) + os.pathsep + env.get("PYTHONPATH", "")
    completed = subprocess.run(cmd, cwd=str(cwd), env=env)
    return completed.returncode


def main() -> int:
    checks = [
        [sys.executable, "-m", "pytest", "-q", "phase3/test_tester_closed_loop_integration.py", "phase3/test_live_proof_demo.py"],
    ]

    for cmd in checks:
        code = run(cmd, ROOT)
        if code != 0:
            print(f"[verify] FAILED: {' '.join(cmd)}", file=sys.stderr)
            return code

    print("[verify] PASS: project proof and closed-loop integration checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
