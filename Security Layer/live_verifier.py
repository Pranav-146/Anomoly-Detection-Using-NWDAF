"""
live_verifier.py

Driver to simulate posting NWDAF datapoints to a running sa_core and
then run the Security Layer `realtime_engine.run_against_real_nwdaf` to
exercise Phase 2 attribution end-to-end.

Designed to be safe when sa_core is not running: network errors are
caught and printed so you can run the script even when the core isn't up.
"""

from __future__ import annotations

import time
import argparse
from typing import List

from nwdaf_client import NWDAFClientConfig, post_test_datapoint, NWDAFUnavailable
from realtime_engine import run_against_real_nwdaf


def post_sequence(supi: str, origin_sequence: List[str], base_ts: float,
                  cfg: NWDAFClientConfig, attempts: int = 20, spacing: float = 1.0):
    """Post a sequence of windows for `supi` with origins taken from
    `origin_sequence` (cycled)."""
    for i in range(len(origin_sequence)):
        origin = origin_sequence[i]
        ts = base_ts + i * spacing
        try:
            post_test_datapoint(supi=supi, attempts=attempts, failures=int(attempts * 0.25),
                                collected_at=ts, cfg=cfg, origin=origin)
            print(f"posted: supi={supi} window={i} origin={origin} ts={ts}")
        except NWDAFUnavailable as exc:
            print(f"[post_sequence] sa_core unreachable while posting: {exc}")
            raise


def main():
    p = argparse.ArgumentParser(description="Post test datapoints and run realtime verifier")
    p.add_argument("supis", nargs=2, help="Two SUPIs to exercise (consistent, spoofed)")
    p.add_argument("--base-url", default="http://localhost:5000", help="sa_core base URL")
    p.add_argument("--origin-field", default="origin", help="origin_field to smuggle into data_json")
    p.add_argument("--num-windows", type=int, default=6, help="Number of windows to post per SUPI")
    p.add_argument("--attempts", type=int, default=40, help="Attempts per window")
    p.add_argument("--spacing", type=float, default=1.0, help="Seconds between consecutive windows (collected_at) ")
    p.add_argument("--no-post", action="store_true", help="Skip posting and only run the engine against existing data")
    args = p.parse_args()

    cfg = NWDAFClientConfig(base_url=args.base_url, origin_field=args.origin_field)

    supi_consistent, supi_spoofed = args.supis
    now = time.time()

    # Build origin sequences
    consistent_origins = ["cellHome"] * args.num_windows
    # Spoofed: alternate between several origins so attribution should detect inconsistency
    spoof_origins = [f"cellSpoof{i % 3}" for i in range(args.num_windows)]

    if not args.no_post:
        try:
            post_sequence(supi_consistent, consistent_origins, base_ts=now, cfg=cfg,
                          attempts=args.attempts, spacing=args.spacing)
        except NWDAFUnavailable:
            print("Failed to post for consistent SUPI; aborting poster stage.")
            return

        try:
            post_sequence(supi_spoofed, spoof_origins, base_ts=now + args.num_windows * args.spacing,
                          cfg=cfg, attempts=args.attempts, spacing=args.spacing)
        except NWDAFUnavailable:
            print("Failed to post for spoofed SUPI; aborting poster stage.")
            return

    print("Posting done (or skipped). Now running realtime engine against sa_core export...")
    try:
        engine = run_against_real_nwdaf([supi_consistent, supi_spoofed], nwdaf_cfg=cfg, max_polls=2)
        print("Finished run; engine instance returned.")
    except Exception as exc:
        print(f"Error running realtime engine: {exc}")


if __name__ == "__main__":
    main()
