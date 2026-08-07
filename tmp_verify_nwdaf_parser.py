import importlib.util
import sys
from pathlib import Path

root = Path('.')
sys.path.append(str(root / 'Security Layer'))
spec = importlib.util.spec_from_file_location('nwdaf_client', root / 'Security Layer' / 'nwdaf_client.py')
mod = importlib.util.module_from_spec(spec)
sys.modules['nwdaf_client'] = mod
spec.loader.exec_module(mod)

payload = {
    'rows': [{
        'imsi': '001010000000123',
        'data_json': '{"pm_counters": {"AUTH.Att": 3, "AUTH.Fail": 1}, "experiment": {"origin": "legacy-origin"}}',
        'collected_at': 123.0,
        'origin': 'real-origin',
        'cell_id': 'real-cell',
    }],
}
rows = payload['rows']
rows.sort(key=lambda r: r.get('collected_at') or 0.0)
ev = mod._row_to_event(rows[0], window_index=0, origin_field='origin')
print(ev)
print({'origin': ev.origin, 'cell_id': ev.cell_id, 'attempts': ev.attempts, 'failures': ev.failures})
