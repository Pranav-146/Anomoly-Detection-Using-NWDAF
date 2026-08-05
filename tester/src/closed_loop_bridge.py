"""Bridge from tester run results into the closed-loop detection engine."""

from __future__ import annotations

import os
import sys
import time
from typing import Any, Optional

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SECURITY_LAYER_DIR = os.path.join(REPO_ROOT, "Security Layer")
for path in (SECURITY_LAYER_DIR, REPO_ROOT):
    if path not in sys.path:
        sys.path.insert(0, path)

from event_log import WindowEvent


class ClosedLoopBridge:
    """Convert a tester result into a WindowEvent and forward it into the engine."""

    def __init__(self, engine: Optional[Any] = None, adapter: Optional[Any] = None) -> None:
        self.engine = engine
        self.adapter = adapter
        # Per-SUPI monotonic window counters
        self._supi_window_counts: dict[str, int] = {}
        # One-time warning flags
        self._warned_no_supi = False

    def process_result(self, result: Any, params: Optional[dict[str, Any]] = None) -> dict[str, Any]:
        """Inspect a test result and, if possible, forward a security event.

        Behavior:
        - Prefer explicit origin/cell fields from `details` or `params`.
        - If a Gnb object or gnb_name is provided in `params` use that as origin.
        - Maintain per-SUPI window_index counters when not provided or non-monotonic.
        - Emit a one-time warning if SUPI cannot be extracted.
        """
        if self.engine is None:
            return {"forwarded": False, "reason": "no_engine"}

        details = getattr(result, "details", {}) or {}
        if params:
            details = {**params, **details}
        supi = self._extract_supi(details)
        if not supi:
            if not self._warned_no_supi:
                import logging
                log = logging.getLogger("tester.bridge")
                log.warning("ClosedLoopBridge: cannot extract SUPI from test result; skipping forwarding")
                self._warned_no_supi = True
            return {"forwarded": False, "reason": "no_supi"}

        # Determine origin: prefer explicit fields, then gnb object/name in params
        origin = None
        if details.get("origin"):
            origin = details.get("origin")
        elif details.get("cell"):
            origin = details.get("cell")
        else:
            # params may include a gnb object or gnb_name
            gnb = details.get("gnb") or details.get("gNB") or details.get("gnb_obj")
            if gnb and hasattr(gnb, "gnb_name"):
                origin = getattr(gnb, "gnb_name")
            else:
                # gnb_name string
                origin = details.get("gnb_name") or details.get("gnbName")

        # Fallback to a safe label if nothing found
        if not origin:
            origin = "unknown_gnb"

        # Window index handling: prefer provided, otherwise use per-SUPI monotonic counter
        provided_index = details.get("window_index")
        try:
            provided_index = int(provided_index) if provided_index is not None else None
        except Exception:
            provided_index = None

        last_index = self._supi_window_counts.get(str(supi), -1)
        if provided_index is None:
            window_index = last_index + 1
        else:
            # Ensure monotonic non-decreasing: if provided <= last_index, bump
            if provided_index <= last_index:
                window_index = last_index + 1
            else:
                window_index = provided_index
        # Persist new last index
        self._supi_window_counts[str(supi)] = window_index

        event = WindowEvent(
            supi=str(supi),
            origin=str(origin),
            window_index=int(window_index),
            attempts=int(details.get("attempts", details.get("attempt_count", 1))),
            failures=int(details.get("failures", details.get("failure_count", 0))),
            timestamp=float(details.get("timestamp", time.time())),
        )

        processed = self.engine.process_event(event, now=event.timestamp)
        return {
            "forwarded": True,
            "supi": event.supi,
            "candidate": bool(processed.get("candidate")),
            "decision": None,
            "event": {
                "origin": event.origin,
                "window_index": event.window_index,
                "attempts": event.attempts,
                "failures": event.failures,
                "timestamp": event.timestamp,
            },
            "result": processed,
        }

    @staticmethod
    def _extract_supi(details: dict[str, Any]) -> Optional[str]:
        for key in ("supi", "imsi", "subscriber", "target_supi", "target_imsi"):
            value = details.get(key)
            if value:
                return str(value)
        return None
