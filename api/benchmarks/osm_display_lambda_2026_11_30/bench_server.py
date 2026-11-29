"""Local probe ONLY: existing display routes + Mangum; no transit startup/AWS SDK.

Default Lambda-image CMD tests the real adapter via RIE. Executing this module
instead runs loopback-published HTTP probes. /profile is not a deployment API.
"""
import time
STARTED = time.perf_counter()
import json
import os
from pathlib import Path
import resource
import threading

from fastapi import FastAPI
from mangum import Mangum
import display_walk_geometry
from app.display_walk_routes import register_display_walk_routes

counts = dict(loads=0, active_loads=0, max_active_loads=0, load_seconds=[])
lock = threading.Lock()
original_load = display_walk_geometry.load_network


def counted_load(*args):
    started = time.perf_counter()
    with lock:
        counts['loads'] += 1
        counts['active_loads'] += 1
        counts['max_active_loads'] = max(counts['max_active_loads'], counts['active_loads'])
    try:
        return original_load(*args)
    finally:
        with lock:
            counts['active_loads'] -= 1
            counts['load_seconds'].append(time.perf_counter() - started)


display_walk_geometry.load_network = counted_load
app = FastAPI()
register_display_walk_routes(app)


def memory():
    fields = {}
    for line in Path('/proc/self/status').read_text().splitlines():
        if line.startswith(('VmRSS:', 'VmHWM:')):
            key, number, _ = line.split()
            fields[key.rstrip(':')] = int(number) * 1024
    for name in ('memory.current', 'memory.peak', 'memory.max', 'cpu.max'):
        path = Path('/sys/fs/cgroup') / name
        if path.exists():
            fields[name] = path.read_text().strip()
    fields['rusage_peak_bytes'] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024
    return fields


@app.get('/profile/health')
def health():
    with lock:
        snapshot = json.loads(json.dumps(counts))
    return dict(memory=memory(), loads=snapshot, import_seconds=IMPORTED - STARTED)


handler = Mangum(app, lifespan='off')
IMPORTED = time.perf_counter()

if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host='0.0.0.0', port=8080, log_level='warning')
