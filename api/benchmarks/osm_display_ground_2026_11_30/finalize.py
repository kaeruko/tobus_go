"""Seal source, patches, evidence hashes and read-only release gates for resume.

--evidence DIRECTORY --output NEW_DIRECTORY inside evidence. Does not stage,
commit, publish, call AWS, or deploy. Live read-only gates must already exist.
"""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import argparse

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'api'))
from display_walk_geometry import load_network


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('evidence', 'output'):
        p.add_argument('--'+name, type=Path, required=True)
    a = p.parse_args(); folder = a.evidence.resolve(); out = a.output.resolve()
    if out.exists() or folder not in out.parents:
        p.error('output must be new and inside evidence')
    command = lambda *args: subprocess.check_output(args, cwd=ROOT)
    if command('git','branch','--show-current').decode().strip() != 'main':
        raise ValueError('main required')
    if (folder/'remote-main-preseal.txt').read_text().strip() != command('git','rev-parse','HEAD').decode().strip():
        raise ValueError('remote/head changed')
    if (folder/'auto-deploy-preseal.txt').read_text().strip() != 'false':
        raise ValueError('auto deploy must remain false')
    previous = ROOT/'.automation/osm-facility-access-2026-11-30'
    read = lambda p: json.loads(p.read_text(encoding='utf-8-sig'))
    if read(folder/'production-preseal.json') != read(previous/'production-final.json'):
        raise ValueError('production reference changed')
    if command('git','diff','--binary','--','lib/l10n/app_localizations_*.dart') != (previous/'initial-working.patch').read_bytes():
        raise ValueError('preexisting generated localization changes were modified')
    for row in read(previous/'untracked-preservation.json'):
        if row['path'].startswith('api/benchmarks/tokyo_') and sha(ROOT/row['path']) != row['sha256']:
            raise ValueError('preexisting untracked source changed')
    baseline=load_network(ROOT/'.automation/osm-existing-lambda-deploy-2026-11-30/context/osm/network.json.gz',
        '747819f74d8742201fb3b3e34ed6f53b5deac547b98baaf618e47d647ba3780d')
    candidate=load_network(folder/'group-network-v3.json.gz',
        'd2bf34c956bc5a55c1fe715e3a3a7f9a80b4022d0e4d697d86bec0e7453109c3')
    if baseline['tiles'] != candidate['tiles'] or baseline['source'] != candidate['source']:
        raise ValueError('OSM source tiles changed')
    package=folder/'group-release-preparation'
    for line in (package/'SHA256SUMS.txt').read_text().splitlines():
        expected,name=line.split('  ',1)
        path=(package/name).resolve()
        if package not in path.parents or sha(path)!=expected:
            raise ValueError('package checksum mismatch')
    for name in ('display_walk_geometry.py','display_walk_facilities.py','app/display_walk_routes.py'):
        checks=[sha(ROOT/'api'/name),sha(package/'build-code'/name),sha(folder/'group-release-coexist/context'/name)]
        if len(set(checks)) != 1:
            raise ValueError('tested source differs from final package: '+name)
    report = read(folder/'group-release-coexist/result.json')
    if not report['baseline_and_candidate_search_equal'] or not report['no_deployment']:
        raise ValueError('coexistence gate failed')
    out.mkdir(parents=True)
    (out/'working.patch').write_bytes(command('git','diff','--binary'))
    (out/'index.patch').write_bytes(command('git','diff','--cached','--binary'))
    (out/'status.txt').write_bytes(command('git','status','--short','--branch'))
    files=set(command('git','diff','--name-only').decode().splitlines())
    files.update(command('git','ls-files','--others','--exclude-standard').decode().splitlines())
    for name in sorted(files):
        source=(ROOT/name).resolve()
        if ROOT not in source.parents or not source.is_file():
            raise ValueError('unexpected source snapshot path')
        target=out/'source'/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,target)
    hashes=[]
    for parent, dirs, names in os.walk(folder):
        dirs[:]=[d for d in dirs if d!='python-deps']
        for name in sorted(names):
            path=Path(parent)/name
            hashes.append(dict(path=path.relative_to(folder).as_posix(),bytes=path.stat().st_size,sha256=sha(path)))
    (out/'evidence-sha256.json').write_text(json.dumps(dict(
        main_preserved=True,production_unchanged=True,auto_deploy=False,
        original_osm_tiles_unchanged=True,package_source_equals_tested=True,
        deployment_performed=False,new_commit_ci_pending=True,files=hashes),ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps(dict(sealed_files=len(hashes),source_files=len(files),production_unchanged=True)))


if __name__=='__main__':
    main()
