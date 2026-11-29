"""Local-only display endpoint for real HTTP Flutter integration, no transit startup.

python api/benchmarks/osm_display_2026_11_29/serve.py --network <file> --sha256 <hash>
Never loads api/.env or any production graph. Bind only to loopback.
"""
import argparse
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'api'))

from fastapi import FastAPI
import uvicorn
from app.display_walk_routes import register_display_walk_routes


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--network', type=Path, required=True)
    parser.add_argument('--sha256', required=True)
    parser.add_argument('--port', type=int, default=8768)
    args = parser.parse_args()
    os.environ['OSM_DISPLAY_NETWORK_PATH'] = str(args.network.resolve())
    os.environ['OSM_DISPLAY_NETWORK_SHA256'] = args.sha256
    app = FastAPI()
    register_display_walk_routes(app)
    @app.get('/healthz')
    def health():
        return {'status': 'local-display-test'}
    uvicorn.run(app, host='127.0.0.1', port=args.port, log_level='info')


if __name__ == '__main__':
    main()
