"""Trace non-ground display edges back to pinned OSM highway way tags.

--pbf --pbf-sha256 --audit --output new.json. No level reclassification.
"""
import argparse
import hashlib
import json
from pathlib import Path


def main():
    import osmium
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('pbf','audit','output'):
        p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--pbf-sha256',required=True)
    a=p.parse_args()
    if a.output.exists():p.error('use new output')
    with a.pbf.open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=a.pbf_sha256:raise ValueError('PBF SHA mismatch')
    audit=json.loads(a.audit.read_text(encoding='utf8'))
    pairs={frozenset(s[:2]) for r in audit['improved'] for leg in r['legs'] for s in leg['nonground_matches']}
    nodes=set().union(*pairs) if pairs else set()
    rows=[]
    for w in osmium.FileProcessor(a.pbf,osmium.osm.WAY).with_filter(osmium.filter.KeyFilter('highway')):
        refs=[n.ref for n in w.nodes]
        if not nodes.intersection(refs):continue
        found=[sorted(pair) for pair in pairs if any(pair==frozenset((u,v)) for u,v in zip(refs,refs[1:]))]
        if found:rows.append(dict(way=w.id,tags=dict(w.tags),pairs=found,refs=refs))
    a.output.write_text(json.dumps(dict(pbf_sha256=a.pbf_sha256,ways=rows),ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps(rows,ensure_ascii=False))


if __name__=='__main__':main()
