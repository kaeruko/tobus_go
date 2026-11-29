"""Run loopback API and Flutter tests, saving evidence, stopping on failure.

Run from repository root with Python 3.12. Needs flutter on PATH. Uses the
standalone artifact under --evidence; never reads a production graph or .env.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[3]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--evidence', type=Path, default=ROOT / '.automation/osm-display-implementation-2026-11-29')
    args = parser.parse_args(); evidence = args.evidence.resolve()
    network = evidence / 'display-network.json.gz'
    digest = hashlib.sha256(network.read_bytes()).hexdigest()
    flutter = shutil.which('flutter')
    if not flutter:
        raise RuntimeError('Flutter must be on PATH')
    with (evidence / 'integration-api.log').open('w', encoding='utf8') as api_log:
        server = subprocess.Popen([sys.executable, '-X', 'utf8', str(Path(__file__).with_name('serve.py')),
                                   '--network', str(network), '--sha256', digest],
                                  cwd=ROOT, stdout=api_log, stderr=subprocess.STDOUT)
        try:
            ready = False
            for _ in range(80):
                if server.poll() is not None:
                    raise RuntimeError('Local display API exited early')
                try:
                    with urllib.request.urlopen('http://127.0.0.1:8768/healthz', timeout=.5) as response:
                        ready = response.status == 200
                    if ready:
                        break
                except OSError:
                    time.sleep(.1)
            if not ready:
                raise RuntimeError('Local display API did not start')
            command = [flutter, 'test', '--no-pub', '--fail-fast', '--timeout=60s', '--reporter', 'expanded',
                       '--dart-define=LIVE_DISPLAY_GEOMETRY=true',
                       '--dart-define=DISPLAY_API_BASE=http://127.0.0.1:8768',
                       '--dart-define=DISPLAY_EVIDENCE_DIR=' + str(evidence),
                       'test/display_walk_geometry_service_test.dart',
                       'test/display_walk_geometry_live_test.dart',
                       'test/route_map_preview_test.dart', 'test/route_map_segment_test.dart',
                       'test/leg_route_geometry_test.dart', 'test/route_search_inflight_test.dart']
            with (evidence / 'flutter-tests.log').open('w', encoding='utf8') as log:
                run = subprocess.run(command, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
            print((evidence / 'flutter-tests.log').read_text(encoding='utf8')[-5000:])
            (evidence / 'flutter-run.json').write_text(json.dumps(dict(command=command, exit_code=run.returncode,
                                                                     artifact_sha256=digest), indent=2), encoding='utf8')
            if run.returncode:
                raise SystemExit(run.returncode)
        finally:
            server.terminate()
            server.wait(timeout=10)


if __name__ == '__main__':
    main()
