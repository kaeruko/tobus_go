"""Run fresh Lambda processes sequentially and in 3 separate parallel containers.

Usage: python .../run_docker.py --image IMAGE --output NEW_DIRECTORY
Outputs include subprocess logs, pinned inputs, image ID and per-phase results.
Docker has no network; only SHA-verified fixtures replace S3. Product files are
never patched by this runner. 1.7 CPU / 3008 MiB matches previous release trials.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[3]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--image', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    out = args.output.resolve()
    image = subprocess.check_output(['docker', 'image', 'inspect', args.image,
        '--format', '{{.Id}}'], text=True).strip()
    inputs = ROOT / '.automation/osm-existing-lambda-deploy-2026-11-30/traffic-inputs'
    (out / 'conditions.json').write_text(json.dumps(dict(image=image, cpus=1.7,
        memory_mib=3008, network='none', inputs=str(inputs),
        verification=json.loads((inputs / 'verification.json').read_text())), indent=2))
    def run(label, cases):
        command = ['docker', 'run', '--rm', '--pull=never', '--network', 'none',
            '--memory', '3008m', '--memory-swap', '3008m', '--cpus', '1.7',
            '--mount', f'type=bind,source={inputs},target=/inputs,readonly',
            '--mount', f'type=bind,source={Path(__file__).resolve().parent},target=/probe,readonly',
            '--mount', f'type=bind,source={out},target=/evidence',
            '--entrypoint', 'python', image, '/probe/probe_lambda.py',
            '--label', label, '--cases', *map(str, cases)]
        with (out / f'{label}.log').open('xb') as log:
            subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=True, timeout=120)
        print(label, (out / f'{label}-measurements.json').read_text(), flush=True)
    for i in range(3):
        run(f'single-{i}', [i, i])
    run('sequential', [0, 1, 2, 0, 1, 2])
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(lambda i: run(f'parallel-{i}', [i, i]), range(3)))


if __name__ == '__main__':
    main()
