import pytest

from phase3.run_live_proof_demo import _validate_audit_rows


def test_validate_audit_rows_accepts_real_audit_rows():
    rows = [
        {
            "timestamp": "1740000000.0",
            "supi": "imsi-208950000000001",
            "action": "SESSION_RELEASE",
            "detection_source": "RULE",
            "reason": "Detection event from NWDAF export; real Core data used",
            "target_type": "supi",
            "target_id": "imsi-208950000000001",
            "subscriber_protected": "False",
        }
    ]
    ok, msg = _validate_audit_rows(rows)
    assert ok is True, msg


def test_validate_audit_rows_rejects_synthetic_fallbacks():
    rows = [
        {
            "timestamp": "100.0",
            "supi": "demo-supi",
            "action": "LOG_ONLY",
            "detection_source": "RULE",
            "reason": "Tier 1 hard rule triggered",
            "target_type": "supi",
            "target_id": "demo-supi",
            "subscriber_protected": "False",
        }
    ]
    ok, msg = _validate_audit_rows(rows)
    assert ok is False
    assert "synthetic" in msg.lower() or "demo-supi" in msg.lower()
