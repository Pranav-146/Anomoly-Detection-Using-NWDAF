#!/usr/bin/env python3
"""Run project verification checks for the full demo pipeline.

This script runs the existing unit-level pytest checks and, when a live Core is
reachable at NWDAF_BASE_URL, executes the end-to-end live proof demo entrypoint.
"""

from __future__ import annotations

import os
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def _check_live_core_reachable(base_url: str) -> bool:
    url = f"{base_url.rstrip('/')}/api/nwdaf/export?analytics_id=ABNORMAL_BEHAVIOUR&imsi=probe&limit=1"
    try:
        req = urllib.request.Request(url, method="GET")
        with urllib.request.urlopen(req, timeout=3.0) as resp:
            return resp.status == 200
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, ConnectionError, OSError):
        return False


def _run_pytest() -> int:
    test_targets = [
        "../phase3/test_tester_closed_loop_integration.py",
        "../phase3/test_live_proof_demo.py",
    ]
    cmd = [sys.executable, "-m", "pytest", "-q", *test_targets]
    print("Running unit tests...")
    env = {**os.environ, "PYTHONPATH": "."}
    result = subprocess.run(cmd, cwd=REPO_ROOT / "tester", env=env, text=True)
    return result.returncode


def _run_live_proof(base_url: str) -> str:
    print(f"Live Core check: probing {base_url}")
    if not _check_live_core_reachable(base_url):
        print(f"Skipping live end-to-end proof: no reachable Core at {base_url}")
        return "skipped_no_core"

    print("Running live end-to-end proof demo...")
    cmd = [sys.executable, "phase3/run_live_proof_demo.py"]
    result = subprocess.run(cmd, cwd=REPO_ROOT, text=True)
    if result.returncode == 0:
        return "passed"
    return "failed"


def main() -> int:
    base_url = os.environ.get("NWDAF_BASE_URL", "http://localhost:5000")

    unit_result = _run_pytest()
    live_result = _run_live_proof(base_url)

    print("\nVerification summary")
    print(f"- unit tests passed: {'yes' if unit_result == 0 else 'no'}")
    if live_result == "passed":
        print("- live end-to-end proof: PASSED")
    elif live_result == "failed":
        print("- live end-to-end proof: FAILED")
    else:
        print(f"- live end-to-end proof: SKIPPED (no reachable Core at {base_url})")

    if unit_result != 0:
        return unit_result
    if live_result == "failed":
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
