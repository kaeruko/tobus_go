"""Explain missing entrance nodes using actual incident PBF ways and compiler rules.

--pbf --pbf-sha256 --inventory --output (new JSON). No data rebuild.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'api'))
from tokyo_osm_build import way_profile, _blocked_node


def main():
    import osmium
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('pbf','inventory','output'):
        p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--pbf-sha256',required=True)
    a=p.parse_args()
    if a.output.exists():
        p.error('use new output')
    with a.pbf.open('rb') as stream:
        if hashlib.file_digest(stream,'sha256').hexdigest()!=a.pbf_sha256:
            raise ValueError('PBF SHA mismatch')
    data=json.loads(a.inventory.read_text(encoding='utf8'))
    if data['pbf_sha256']!=a.pbf_sha256:
        raise ValueError('inventory source mismatch')
    entries={e['id']:dict(e,incident_ways=[],node_blocked=_blocked_node(e['tags'])) for e in data['entrances']}
    for w in osmium.FileProcessor(a.pbf,osmium.osm.WAY).with_filter(osmium.filter.KeyFilter('highway')):
        ids=[n.ref for n in w.nodes]
        matches=entries.keys() & set(ids)
        if not matches:
            continue
        tags=dict(w.tags); profile=way_profile(tags)
        for nid in matches:
            entries[nid]['incident_ways'].append(dict(id=w.id,tags=tags,profile=profile,refs=ids))
    a.output.write_text(json.dumps(dict(pbf_sha256=a.pbf_sha256,entrances=list(entries.values())),ensure_ascii=False,indent=2),encoding='utf8')
    print('entrances',len(entries))


if __name__=='__main__':
    main()
