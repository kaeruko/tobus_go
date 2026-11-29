"""Local co-resident validation using the real production app factory.

Read-only mounted, SHA-verified production assets replace ONLY S3 download.
External realtime maintenance is disabled equally for baseline/candidate. No
credentials, transit rewrites or search implementation patches are used.
"""
import time
STARTED=time.perf_counter()
import hashlib
import json
from pathlib import Path
import resource
import os
import sys
sys.path.insert(0,'/var/task')

from gtfs_state import LambdaCompiledAssets
import app.tokyo_runtime_fast as runtime

folder=Path('/inputs')
verification=json.loads((folder/'verification.json').read_text())
for row in verification['files']:
    assert hashlib.sha256((folder/row['filename']).read_bytes()).hexdigest()==row['sha256']
assets=LambdaCompiledAssets(str(folder/'app_data.pkl'),str(folder/'compiled.pkl.gz'),verification['source_sha256'])
runtime.download_compiled_lambda_assets=lambda _:assets
async def no_external_realtime(_):
    return
runtime.fetch_realtime_data_loop=no_external_realtime

from app.app_factory import create_app
app=create_app('lambda')

@app.get('/profile/health')
def profile():
    values={}
    for line in Path('/proc/self/status').read_text().splitlines():
        if line.startswith(('VmRSS:','VmHWM:')):
            name,number,_=line.split();values[name[:-1]]=int(number)*1024
    for name in ('memory.current','memory.peak','memory.max','cpu.max'):
        path=Path('/sys/fs/cgroup')/name
        if path.exists():values[name]=path.read_text().strip()
    return dict(memory=values,seconds_since_import=time.perf_counter()-STARTED,ready=app.state.loading_status)

if __name__=='__main__':
    import uvicorn
    uvicorn.run(app,host='0.0.0.0',port=8080,log_level='warning')
