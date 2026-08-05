"""Attribution and contextual risk assessment for Stage 2.

This module implements a lightweight in-memory origin-history store and a
simple attribution policy used by the realtime engine.

Policy (Phase 2):
- Track per-SUPI observed origins (origin identifier / cell_id) and counts.
- Baseline windows required to form a stable history: MIN_BASELINE_WINDOWS.
- If insufficient history -> cold-start: return target="none" (log-only),
  low confidence, do NOT auto-enforce.
- If flagged_origin matches established origin (majority of history) ->
  target="supi" (enforce subscriber).
- If flagged_origin is new/inconsistent -> target="origin", include
  "subscriber_protected": True so controller can prefer blocking the origin.

This is intentionally simple and deterministic for Phase 2 testing.
"""

from dataclasses import dataclass
from typing import Dict, Optional


@dataclass
class Stage2Config:
    min_baseline_windows: int = 3
    consistent_threshold: float = 0.6  # fraction of history for a consistent origin


# In-memory origin history store: supi -> origin -> count
_origin_history: Dict[str, Dict[str, int]] = {}
_total_counts: Dict[str, int] = {}


def clear_store() -> None:
    """Clear the in-memory store (useful for tests)."""
    _origin_history.clear()
    _total_counts.clear()


def observe_origin(supi: str, origin: str) -> None:
    """Record an observed origin for a SUPI (one window of evidence).

    For Phase 2 we treat any observed event as history; in future iterations
    this should only record successful authentications.
    """
    if supi == "" or origin == "":
        return
    m = _origin_history.setdefault(supi, {})
    m[origin] = m.get(origin, 0) + 1
    _total_counts[supi] = _total_counts.get(supi, 0) + 1


def get_history(supi: str) -> Dict[str, int]:
    return dict(_origin_history.get(supi, {}))


def attribute(supi: str, flagged_origin: str, history: Optional[Dict[str, int]] = None,
              is_fanout_candidate: bool = False,
              cfg: Stage2Config = Stage2Config()) -> dict:
    """Return an attribution decision for a Stage 1 candidate.

    Returns a dict with at least: supi, origin, target, reason, confidence,
    context. `target` is one of: "supi", "origin", or "none" (log-only).
    """
    # Fan-out detection is out-of-scope; ignore the flag explicitly.
    _ = is_fanout_candidate

    hist = history if history is not None else get_history(supi)
    total = sum(hist.values())

    # Cold-start: insufficient evidence
    if total < cfg.min_baseline_windows:
        return {
            "supi": supi,
            "origin": flagged_origin,
            "target": "none",
            "reason": "cold_start_insufficient_history",
            "confidence": 0.1,
            "context": {"history_count": total, "serving_origin": flagged_origin},
        }

    # If flagged_origin matches a dominant historical origin -> subscriber
    origin_count = hist.get(flagged_origin, 0)
    fraction = origin_count / float(total) if total > 0 else 0.0
    if fraction >= cfg.consistent_threshold:
        return {
            "supi": supi,
            "origin": flagged_origin,
            "target": "supi",
            "reason": "consistent_origin",
            "confidence": 0.9,
            "context": {"history_count": total, "origin_count": origin_count},
        }

    # New/inconsistent origin -> block origin, protect subscriber
    return {
        "supi": supi,
        "origin": flagged_origin,
        "target": "origin",
        "reason": "inconsistent_origin",
        "confidence": 0.6,
        "subscriber_protected": True,
        "context": {"history_count": total, "origin_count": origin_count},
    }
