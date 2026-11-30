"""Preserve final source snapshots, diffs and evidence hashes for resume.

--evidence DIRECTORY --output NEW_DIRECTORY inside evidence. Excludes installed
python-deps from evidence hashing. Never stages, commits, publishes or deploys.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess

ROOT=Path(__file__).resolve().parents[3]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('evidence','output'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();evidence=a.evidence.resolve();out=a.output.resolve()
    if out.exists() or evidence not in out.parents:p.error('output must be new and inside evidence')
    out.mkdir(parents=True)
    command=lambda *args:subprocess.check_output(args,cwd=ROOT)
    (out/'working.patch').write_bytes(command('git','diff','--binary'))
    (out/'index.patch').write_bytes(command('git','diff','--cached','--binary'))
    (out/'status.txt').write_bytes(command('git','status','--short','--branch'))
    sources=list(Path(__file__).resolve().parent.glob('*.py'))+[ROOT/s for s in (
        'api/display_walk_facilities.py','api/display_walk_geometry.py','api/enrich_display_walk_network.py',
        'api/tests/test_display_walk_geometry.py','api/benchmarks/osm_existing_lambda_2026_11_30/probe.py',
        'docs/osm-display-facility-access-2026-11-30.md','docs/osm-display-facility-validation-2026-11-30.md')]
    for source in sources:
        target=out/'source'/source.relative_to(ROOT)
        target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,target)
    initial=json.loads((evidence/'production-public-diagnostic.json').read_text(encoding='utf8'))['function']
    final=json.loads((evidence/'production-final.json').read_text(encoding='utf-8-sig'))
    if initial!=final:raise ValueError('production state changed')
    if (evidence/'auto-deploy-final.txt').read_text().strip()!='false':raise ValueError('auto deploy is not false')
    if (evidence/'remote-main-final.txt').read_text().strip()!=command('git','rev-parse','HEAD').decode().strip():
        raise ValueError('main changed')
    rows=[]
    for folder,dirs,names in os.walk(evidence):
        dirs[:]=[d for d in dirs if d!='python-deps']
        for name in sorted(names):
            file=Path(folder)/name
            with file.open('rb') as stream:sha=hashlib.file_digest(stream,'sha256').hexdigest()
            rows.append(dict(path=file.relative_to(evidence).as_posix(),bytes=file.stat().st_size,sha256=sha))
    (out/'evidence-sha256.json').write_text(json.dumps(dict(production_unchanged=True,auto_deploy=False,
        branch='main',files=rows),ensure_ascii=False,indent=2),encoding='utf8')
    print('sealed',len(rows),'files')


if __name__=='__main__':main()
