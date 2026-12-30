"""Build from the locally cached isolated API image. Never upload a checkout or credentials."""
from pathlib import Path
import hashlib
import json
import shutil
import subprocess
import sys

d = Path(sys.argv[1]).resolve()
d.mkdir(exist_ok=False)
ctx = d / 'image'
ctx.mkdir()
verified = d.parent / "toei-gtfs-publication-2026-12-30/verified"
for name in ("incident", "current"):
    z = verified / name / "source.zip"
    if hashlib.sha256(z.read_bytes()).hexdigest() != json.loads((verified / (name+'.json')).read_bytes())['source_sha256']:
        raise ValueError("ZIP changed")
    shutil.copyfile(z, ctx / (name + '.zip'))
for path in [Path(__file__).with_name("adapter.py"), Path("api/benchmarks/toei_publication_invoke.py"),
             *Path("api").glob("toei_gtfs_*.py"), Path("api/production_health_probe.py")]:
    shutil.copyfile(path, ctx / path.name)
base = "toeigo-pubcheck-dec30:3.11"
base_id = subprocess.check_output(["docker","image","inspect","--format={{.Id}}",base]).decode().strip()
if base_id != "sha256:e685d8d489afa1b1813e37775ecd86d26da997ab08db2f1f446e713dda10e92a":
    raise RuntimeError("unreviewed base image")
(ctx/"Dockerfile").write_text("FROM "+base+"\nCOPY *.py *.zip /var/task/\n")
tag = "toeigo-weekly-lab:" + hashlib.sha256(str(d).encode()).hexdigest()[:12]
with (d/"build.log").open("wb") as log:
    subprocess.run(["docker","build","--network=none","--provenance=false","--platform=linux/amd64",
                    "-t",tag,str(ctx)],stdout=log,stderr=subprocess.STDOUT,check=True)
out = subprocess.check_output(["docker","run","--rm","--network","none","--entrypoint","python",tag,"-c",
    "import adapter,server,toei_gtfs_weekly,toei_gtfs_stage_refresh as s;print(s.builder_code_sha256())"])
(d/"build.json").write_text(json.dumps(dict(tag=tag, base=base_id, code=out.decode().strip().splitlines()[-1],
    image=subprocess.check_output(["docker","inspect","--format={{.Id}}",tag]).decode().strip())))
print((d/"build.json").read_text())
