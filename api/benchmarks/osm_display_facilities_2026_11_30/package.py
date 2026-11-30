"""Prepare, but never publish, the ODbL candidate data offer.

--evidence --output new directory. An explicit release_ready=false gate is kept:
Ikebukuro and non-ground quality checks remain unresolved. Only allowlisted
OSM-derived data/code enter this folder; no Places cases, traffic or AWS config.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import gzip

ROOT=Path(__file__).resolve().parents[3]
EXPECTED='8fe36bd1474237a917c450e58c46f60a930226c21247614e88cd2c6b0b447add'


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('evidence','output'):p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--gate',default='HOLD: Ikebukuro unresolved; two diagnostic walks traverse non-ground edges; other facilities deferred')
    p.add_argument('--network',type=Path)
    p.add_argument('--network-sha256',default=EXPECTED)
    p.add_argument('--facilities',type=Path)
    a=p.parse_args()
    if a.output.exists():p.error('use new output')
    artifact=a.network or a.evidence/'reviewed-network-exact-v2.json.gz'
    expected=a.network_sha256
    if sha(artifact)!=expected:raise ValueError('candidate SHA mismatch')
    facility_file=a.facilities or a.evidence/'reviewed-facilities-final.json'
    facilities=json.loads(facility_file.read_text(encoding='utf8'))
    payload=json.loads(gzip.decompress(artifact.read_bytes()))
    if payload['facilities']!=facilities:raise ValueError('packaged manifest differs from embedded data')
    artifact_format=payload['schema']
    del payload
    a.output.mkdir(parents=True)
    shutil.copy2(artifact,a.output/'network.json.gz')
    shutil.copy2(facility_file,a.output/'facilities.json')
    code=a.output/'build-code';code.mkdir()
    for n in ('display_walk_geometry.py','display_walk_facilities.py','enrich_display_walk_network.py','app/display_walk_routes.py'):
        (code/n).parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(ROOT/'api'/n,code/n)
    manifest=dict(schema='osm_display_artifact_manifest/v1',release_ready=False,
        gate=a.gate,
        artifact=dict(filename='network.json.gz',bytes=artifact.stat().st_size,sha256=expected,format=artifact_format),
        source=dict(source_url='https://download.geofabrik.de/asia/japan/kanto-261124.osm.pbf',source_date='2026-11-24',
            sha256='951b10f04f0405e9d8aa3148902716b2c066523c718fce1f970ea996ec59c4e4'),
        base_artifact=dict(sha256='747819f74d8742201fb3b3e34ed6f53b5deac547b98baaf618e47d647ba3780d',
            url='https://github.com/kaeruko/tobus_go/releases/download/osm-walk-display-data-2026-11-30/network.json.gz'),
        license=dict(spdx='ODbL-1.0',attribution='© OpenStreetMap contributors',
            attribution_url='https://www.openstreetmap.org/copyright',license_url='https://opendatacommons.org/licenses/odbl/1-0/',
            derivative_database=True,public_distribution_url=None,public_distribution_ready=False),
        facilities_sha256=sha(a.output/'facilities.json'),
        builder=dict(base_git_revision=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
            local_overlay={n.relative_to(code).as_posix():sha(n) for n in code.rglob('*') if n.is_file()},
            command='python api/enrich_display_walk_network.py --network <verified-base> --network-sha256 <base_sha> --facilities facilities.json --facilities-sha256 <facilities_sha> --output <new-network>'),
        changes=f'Unmodified OSM tiles; {len(facilities["facilities"])} reviewed building(s), {len(facilities.get("groups",[]))} explicitly selected station group(s). Facility access uses ground-only display routing.',
        contains_transit_graph=False,contains_places_coordinates=False)
    (a.output/'artifact-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8')
    (a.output/'OSM-DATA-NOTICE.txt').write_text('''UNRELEASED EXPERIMENTAL CANDIDATE — NOT APPROVED FOR PRODUCTION
© OpenStreetMap contributors
https://www.openstreetmap.org/copyright
Database licensed under ODbL 1.0:
https://opendatacommons.org/licenses/odbl/1-0/
Pinned source: https://download.geofabrik.de/asia/japan/kanto-261124.osm.pbf (2026-11-24)
Source SHA-256: 951b10f04f0405e9d8aa3148902716b2c066523c718fce1f970ea996ec59c4e4
Derived database: unmodified pedestrian tiles plus reviewed OSM facility metadata.
No indoor path, coordinate connector, transit data or Google Places data added.
See artifact-manifest.json, facilities.json and build-code for exact provenance.
The existing public v1 release remains unchanged. Publish a distinct verified
data offer and update the notice before any separately approved production use.
''',encoding='utf8')
    files=sorted(f for f in a.output.rglob('*') if f.is_file())
    (a.output/'SHA256SUMS.txt').write_text(''.join(sha(f)+'  '+f.relative_to(a.output).as_posix()+'\n' for f in files),encoding='utf8')
    print(json.dumps(dict(release_ready=False,artifact_sha256=expected,files=len(files)+1)))


if __name__=='__main__':main()
