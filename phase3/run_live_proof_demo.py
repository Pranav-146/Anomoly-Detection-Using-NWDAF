#!/usr/bin/env python3
"""Live proof script for the NWDAF closed-loop pipeline.

This is the final verification artifact for Phase 6 / proof mode.
It intentionally refuses to treat any synthetic demo or hard-coded fallback as
acceptable evidence. The script must read from the real security audit trail and
must reject synthetic rows such as demo-supi, cellA, or any "Tier 1 hard rule
triggered" style records that are not backed by live Core-sourced data.
"""

from __future__ import annotations

import csv
import json
import os
import sys
from pathlib import Path
from typing import Iterable

REPO_ROOT = Path(__file__).resolve().parent.parent
SECURITY_LAYER_DIR = REPO_ROOT / "Security Layer"
if str(SECURITY_LAYER_DIR) not in sys.path:
    sys.path.insert(0, str(SECURITY_LAYER_DIR))

from nwdaf_client import NWDAFClientConfig, fetch_events, NWDAFUnavailable

AUDIT_PATH = REPO_ROOT / "phase3" / "closed_loop_demo_history.csv"
SYNTHETIC_MARKERS = (
    "demo-supi",
    "cellA",
    "cellZ",
    "live_benign_supi",
    "live_attacker_supi",
    "live_victim_supi",
    "Tier 1 hard rule triggered",
    "Detection candidate raised via fallback path",
    "hardcoded",
)


def _read_audit_rows(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        raise FileNotFoundError(f"Audit trail not found: {path}")
    with path.open("r", newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        return [dict(row) for row in reader]


def _looks_synthetic(row: dict[str, str]) -> bool:
    text = "\n".join(str(v or "") for v in row.values()).lower()
    if "demo-supi" in text or "cella" in text or "cellz" in text:
        return True
    if "tier 1 hard rule triggered" in text:
        return True
    if "detection candidate raised via fallback path" in text:
        return True
    if "live_benign_supi" in text or "live_attacker_supi" in text or "live_victim_supi" in text:
        return True
    return False


def _validate_audit_rows(rows: Iterable[dict[str, str]]) -> tuple[bool, str]:
    rows = list(rows)
    if not rows:
        return False, "No audit rows found in the real audit trail."

    real_rows = []
    for idx, row in enumerate(rows):
        if not row:
            continue
        if _looks_synthetic(row):
            return False, (
                "Synthetic fallback detected in audit trail at row "
                f"{idx}: {row}. Audit trail must come from real Core-sourced events only."
            )
        real_rows.append(row)

    if not real_rows:
        return False, "No non-synthetic audit rows remain after filtering."

    # Require a real, concrete subscriber identifier to indicate genuine Core data.
    bad = [r for r in real_rows if not str(r.get("supi", "")).strip() or str(r.get("supi", "")).startswith("demo")]
    if bad:
        return False, (
            "Audit trail contains missing or synthetic SUPI values: "
            f"{bad[0].get('supi')}"
        )

    return True, f"Validated {len(real_rows)} real audit rows from the live trail."


def _fetch_live_events(supi: str, cfg: NWDAFClientConfig | None = None) -> list:
    cfg = cfg or NWDAFClientConfig(base_url=os.getenv("NWDAF_BASE_URL", "http://localhost:5000"))
    try:
        return fetch_events(supi, cfg, limit=100, since_unix=0.0)
    except NWDAFUnavailable as exc:
        raise RuntimeError(f"Unable to reach the real Core NWDAF endpoint: {exc}") from exc


def _assert_live_feed_is_real(supi: str, cfg: NWDAFClientConfig | None = None) -> list:
    events = _fetch_live_events(supi, cfg)
    if not events:
        raise RuntimeError(
            f"No live NWDAF events were returned for {supi}. "
            "This is not acceptable proof of a real live pipeline."
        )

    for idx, ev in enumerate(events):
        if ev.origin in (None, "", "cellA", "cellZ"):
            # In a real Core export, a missing or defaulted origin is tolerated only
            # if the data source is explicit; we still reject demo-style defaults here.
            if ev.origin in ("cellA", "cellZ"):
                raise RuntimeError(
                    f"Live feed for {supi} returned demo origin '{ev.origin}' at window {idx}; "
                    "hardcoded synthetic fallback is not valid proof."
                )
    return events


def main() -> int:
    """Run the proof and fail loudly if evidence is synthetic or missing."""
    print("[live-proof] Starting live proof against the real NWDAF export trail.")

    # Use a real SUPI that is not a demo/test placeholder.
    target_supi = os.getenv("LIVE_PROOF_SUPI", "imsi-208950000000001")
    cfg = NWDAFClientConfig(
        base_url=os.getenv("NWDAF_BASE_URL", "http://localhost:5000"),
        analytics_id=os.getenv("NWDAF_ANALYTICS_ID", "ABNORMAL_BEHAVIOUR"),
        origin_field=os.getenv("NWDAF_ORIGIN_FIELD") or None,
    )

    print(f"[live-proof] Target SUPI: {target_supi}")
    print(f"[live-proof] NWDAF endpoint: {cfg.base_url}")

    try:
        events = _assert_live_feed_is_real(target_supi, cfg)
        print(f"[live-proof] Real live fetch succeeded: {len(events)} row(s) from NWDAF export.")

        rows = _read_audit_rows(AUDIT_PATH)
        ok, msg = _validate_audit_rows(rows)
        if not ok:
            raise RuntimeError(msg)
        print(f"[live-proof] Audit validation: {msg}")

        # Require at least one row that references the live target SUPI.
        target_rows = [r for r in rows if str(r.get("supi", "")).strip() == target_supi]
        if not target_rows:
            raise RuntimeError(
                f"No audit entry for target SUPI {target_supi} was found in the audit trail. "
                "This is required proof that the live pipeline reached the audit log."
            )
        print(f"[live-proof] Found {len(target_rows)} audit rows for target SUPI {target_supi}.")

        print("[live-proof] PASS: proof is backed by real Core data and the live audit trail.")
        return 0
    except Exception as exc:  # pragma: no cover - CLI guardrail
        print(f"[live-proof] FAIL: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
