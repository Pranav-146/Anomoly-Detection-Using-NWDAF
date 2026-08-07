import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEC_LAYER_DIR = ROOT / "Security Layer"
if str(SEC_LAYER_DIR) not in sys.path:
    sys.path.append(str(SEC_LAYER_DIR))

MODULE_PATH = SEC_LAYER_DIR / "nwdaf_client.py"
SPEC = importlib.util.spec_from_file_location("nwdaf_client", MODULE_PATH)
nwdaf_client = importlib.util.module_from_spec(SPEC)
sys.modules["nwdaf_client"] = nwdaf_client
assert SPEC.loader is not None
SPEC.loader.exec_module(nwdaf_client)


class NWDAFClientTests(unittest.TestCase):
    def test_fetch_events_prefers_top_level_origin_and_cell_id(self):
        row = {
            "imsi": "001010000000123",
            "data_json": '{"pm_counters": {"AUTH.Att": 3, "AUTH.Fail": 1}}',
            "origin": "real-origin",
            "cell_id": "real-cell",
            "collected_at": 123.0,
        }

        original_request_json = nwdaf_client._request_json
        nwdaf_client._request_json = lambda url, timeout: {"rows": [row]}
        try:
            events = nwdaf_client.fetch_events(
                "001010000000123",
                cfg=nwdaf_client.NWDAFClientConfig(base_url="http://example.test"),
                limit=10,
            )
        finally:
            nwdaf_client._request_json = original_request_json

        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].origin, "real-origin")
        self.assertEqual(events[0].cell_id, "real-cell")

    def test_fetch_events_uses_legacy_origin_field_fallback(self):
        row = {
            "imsi": "001010000000456",
            "data_json": '{"pm_counters": {"AUTH.Att": 2, "AUTH.Fail": 1}, "experiment": {"origin": "legacy-origin"}}',
            "collected_at": 456.0,
        }

        original_request_json = nwdaf_client._request_json
        nwdaf_client._request_json = lambda url, timeout: {"rows": [row]}
        try:
            events = nwdaf_client.fetch_events(
                "001010000000456",
                cfg=nwdaf_client.NWDAFClientConfig(
                    base_url="http://example.test",
                    origin_field="origin",
                ),
                limit=10,
            )
        finally:
            nwdaf_client._request_json = original_request_json

        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].origin, "legacy-origin")
        self.assertIsNone(events[0].cell_id)


if __name__ == "__main__":
    unittest.main()
