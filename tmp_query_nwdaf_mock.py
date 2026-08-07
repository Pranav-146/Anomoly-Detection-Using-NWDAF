import json
import urllib.request

req = urllib.request.Request('http://127.0.0.1:5000/api/nwdaf/export?analytics_id=ABNORMAL_BEHAVIOUR&imsi=001010000000123&limit=10&since_unix=0')
with urllib.request.urlopen(req, timeout=5) as resp:
    print(resp.read().decode())
