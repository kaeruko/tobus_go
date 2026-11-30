"""Recover only missing group relation members from the existing pinned PBF.
--inventory --pbf --output NEW.json. Validates pinned source SHA; no download,
network generation, coordinates, or transit data extraction is performed.
"""
import argparse
import hashlib
import json
from pathlib import Path


def main():
    import osmium
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('inventory','pbf','output'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args()
    if a.output.exists():p.error('use a new output')
    d=json.loads(a.inventory.read_text(encoding='utf8'))
    with a.pbf.open('rb') as f:actual=hashlib.file_digest(f,'sha256').hexdigest()
    if actual!=d['pbf_sha256']:raise ValueError('PBF source SHA mismatch')
    relations={r['id']:r for r in d['relations']};extra={};absent=set()
    while True:
        missing={m['ref'] for r in relations.values() if r['tags'].get('public_transport')=='stop_area_group'
            for m in r['members'] if m['type']=='r' and m['ref'] not in relations and m['ref'] not in absent}
        if not missing:break
        found=set()
        for r in osmium.FileProcessor(a.pbf,osmium.osm.RELATION).with_filter(osmium.filter.IdFilter(missing)):
            row=dict(id=r.id,tags=dict(r.tags),version=r.version,
                members=[dict(type=m.type,ref=m.ref,role=m.role) for m in r.members])
            extra[r.id]=row;relations[r.id]=row;found.add(r.id)
        absent.update(missing-found)
    output=dict(pbf_sha256=actual,inventory_sha256=hashlib.sha256(a.inventory.read_bytes()).hexdigest(),
        relations=list(extra.values()),absent_from_pbf=sorted(absent))
    a.output.write_text(json.dumps(output,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps(dict(recovered=len(extra),absent=sorted(absent))))

if __name__=='__main__':main()
