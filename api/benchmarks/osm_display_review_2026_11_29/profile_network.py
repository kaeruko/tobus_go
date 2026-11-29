"""Profile display-only OSM data. Run from repo root with Python 3.12.

build: dedicated osmium==4.3.2 venv, --directory evidence, --label before/after.
serve: ordinary API environment; loopback only, no .env or production startup.
Measurements and source hashes are written only beneath --directory.
"""
import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'api'))


def memory():
    if os.name != 'nt':
        import resource
        return {'peak_rss_bytes': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024}
    from ctypes import wintypes
    class Counters(ctypes.Structure):
        _fields_ = [('cb', wintypes.DWORD), ('faults', wintypes.DWORD),
                    *[(name, ctypes.c_size_t) for name in ('peak', 'rss', 'qpp', 'qp', 'qnp', 'qn', 'page', 'peak_page', 'private')]]
    counters = Counters(); counters.cb = ctypes.sizeof(counters)
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    psapi = ctypes.WinDLL('psapi', use_last_error=True)
    psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
    psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
    if not psapi.GetProcessMemoryInfo(kernel.GetCurrentProcess(), ctypes.byref(counters), counters.cb):
        raise ctypes.WinError(ctypes.get_last_error())
    return {'rss_bytes': counters.rss, 'peak_rss_bytes': counters.peak, 'private_bytes': counters.private}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=['build', 'serve', 'coverage'])
    parser.add_argument('--directory', type=Path, required=True)
    parser.add_argument('--label', default='baseline')
    parser.add_argument('--port', type=int, default=8769)
    parser.add_argument('--with-transit', action='store_true')
    args = parser.parse_args(); folder = args.directory.resolve()
    if args.mode == 'build':
        from tokyo_osm_build import compile_network, load_config
        from display_walk_geometry import write_network
        output = folder / f'{args.label}-network.json.gz'
        if output.exists():
            raise ValueError('Use a new label; never overwrite an existing measurement')
        start = time.perf_counter(); before = memory()
        network = compile_network(load_config(folder / 'coverage-config.json'))
        compiled = time.perf_counter()
        digest = write_network(network, output)
        result = dict(label=args.label, source=network['source'], bounds=network['bounds'], tiles=len(network['tiles']),
                      compressed_tile_bytes=sum(map(len, network['tiles'].values())),
                      artifact_bytes=output.stat().st_size, artifact_sha256=digest,
                      compile_seconds=compiled-start, total_seconds=time.perf_counter()-start,
                      memory_before=before, memory_after=memory(), python=sys.version)
        (folder / f'{args.label}-build.json').write_text(json.dumps(result, indent=2), encoding='utf8')
        print(json.dumps(result, indent=2), flush=True)
    elif args.mode == 'coverage':
        from display_walk_geometry import load_network
        from tokyo_osm_walk import inside, snap
        artifact = folder / f'{args.label}-network.json.gz'
        started = time.perf_counter()
        network = load_network(artifact, hashlib.sha256(artifact.read_bytes()).hexdigest())
        points = json.loads((folder / 'coverage-points.json').read_text(encoding='utf8'))['points']
        rows = []
        for item in points:
            anchor = snap(network, tuple(item['point']))
            rows.append(dict(id=item['id'], inside=inside(network['bounds'], item['point']),
                             matched=anchor is not None, offset_m=anchor.offset if anchor else None))
        result = dict(total=len(rows), inside=sum(x['inside'] for x in rows),
                      matched=sum(x['matched'] for x in rows), seconds=time.perf_counter()-started,
                      memory=memory(), points=rows)
        (folder / f'{args.label}-coverage.json').write_text(json.dumps(result, indent=2), encoding='utf8')
        print(json.dumps({k:v for k,v in result.items() if k!='points'}, indent=2))
    else:
        from fastapi import FastAPI
        import uvicorn
        from app.display_walk_routes import register_display_walk_routes
        artifact = folder / f'{args.label}-network.json.gz'
        os.environ['OSM_DISPLAY_NETWORK_PATH'] = str(artifact)
        os.environ['OSM_DISPLAY_NETWORK_SHA256'] = hashlib.sha256(artifact.read_bytes()).hexdigest()
        # Optional co-resident graph is read only, SHA checked, and never attached
        # to the geometry service. This measures memory, not a production startup.
        transit = None
        if args.with_transit:
            import pickle
            graph = ROOT / '.cache/tokyo-v3-release-20261125/app_data.pkl'
            with graph.open('rb') as file:
                if hashlib.file_digest(file, 'sha256').hexdigest() != '074952198fe859eb32e8c455a2eaf54ae687a291fea14f2d78a59d47a86c8f86':
                    raise ValueError('Unverified transit graph')
            with graph.open('rb') as file:
                transit = pickle.load(file)
        app = FastAPI(); register_display_walk_routes(app)
        @app.get('/profile/health')
        def health():
            return dict(memory=memory(), label=args.label, with_transit=transit is not None)
        uvicorn.run(app, host='127.0.0.1', port=args.port, log_level='warning')


if __name__ == '__main__':
    main()
