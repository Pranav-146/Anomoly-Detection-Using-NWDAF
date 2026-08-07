import json
import urllib.request

body = {
    "source_nf": "AMF",
    "analytics_id": "ABNORMAL_BEHAVIOUR",
    "imsi": "001010000000123",
    "data_json": json.dumps({
        "pm_counters": {"AUTH.Att": 3, "AUTH.Fail": 1},
        "experiment": {"origin": "legacy-origin"},
    }),
    "collected_at": 123.0,
}
req = urllib.request.Request(
    'http://127.0.0.1:5000/api/nwdaf/data',
    data=json.dumps(body).encode(),
    headers={'Content-Type': 'application/json'},
    method='POST',
)
with urllib.request.urlopen(req, timeout=5) as resp:
    print(resp.read().decode())
