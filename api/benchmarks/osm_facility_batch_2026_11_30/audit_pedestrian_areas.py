"""Extract full source geometry of excluded pedestrian areas for review only.

No new edges, no inferred paths, no changes to the production graph.
The report records explicit shared OSM nodes, not proximity connections.
It does not certify passage through a polygon or absence of obstacles.
"""
import argparse
import hashlib
import json
from pathlib import Path

AUDIT_SHA = '407f40fc6321e67e6e332944b67ec465001b51e3ae44a2a6263904526e52077e'
PBF_SHA = '951b10f04f0405e9d8aa3148902716b2c066523c718fce1f970ea996ec59c4e4'
NETWORK_SHA = 'faed6039f01912e7a91be5f38f4c27b48abbc56886d139eb81a5696c1114e66e'


def select_areas(audit):
    if (audit['pbf_sha256'] != PBF_SHA or audit['network_sha256'] != NETWORK_SHA
            or audit['summary']['production_changed'] is not False):
        raise ValueError('unexpected source audit provenance')
    tags = {w['id']: w['tags'] for w in audit['ways']}
    ids = {l['way'] for l in audit['links']
           if l['verdict'] == 'excluded_source_link'
           and tags[l['way']].get('area') == 'yes'
           and tags[l['way']].get('highway') == 'pedestrian'}
    if len(ids) != 4:
        raise ValueError(f'expected four reviewed pedestrian areas, got {sorted(ids)}')
    return ids


def extract(path, ids):
    import osmium
    areas = {}
    for w in osmium.FileProcessor(str(path), osmium.osm.WAY).with_filter(
            osmium.filter.KeyFilter('highway')):
        if w.id in ids:
            areas[w.id] = dict(id=w.id, tags=dict(w.tags), refs=[n.ref for n in w.nodes])
    if set(areas) != ids:
        raise ValueError(f'missing source areas: {sorted(ids - areas.keys())}')
    area_nodes = {n for w in areas.values() for n in w['refs']}
    ways = {}
    required_nodes = set(area_nodes)
    for w in osmium.FileProcessor(str(path), osmium.osm.WAY).with_filter(
            osmium.filter.KeyFilter('highway')):
        refs = [n.ref for n in w.nodes]
        if not area_nodes.intersection(refs):
            continue
        ways[w.id] = dict(id=w.id, tags=dict(w.tags), refs=refs,
                          shared_nodes=sorted(area_nodes.intersection(refs)))
        required_nodes.update(refs)
    relations = []
    for r in osmium.FileProcessor(str(path), osmium.osm.RELATION):
        if any(m.type == 'w' and m.ref in ids for m in r.members):
            relations.append(dict(id=r.id, tags=dict(r.tags),
                                  members=[dict(type=m.type, ref=m.ref, role=m.role)
                                           for m in r.members]))
    # Only the complete areas and explicitly incident highway ways are extracted.
    # Other relation members and spatially intersecting obstacles are NOT surveyed.
    nodes = {}
    for n in osmium.FileProcessor(str(path), osmium.osm.NODE):
        if n.id in required_nodes:
            if not n.location.valid():
                raise ValueError(f'invalid node coordinate: {n.id}')
            nodes[n.id] = dict(id=n.id, tags=dict(n.tags),
                               point=[n.location.lat, n.location.lon])
    if set(nodes) != required_nodes:
        raise ValueError(f'missing nodes: {sorted(required_nodes - nodes.keys())[:20]}')
    for area in areas.values():
        refs = area['refs']
        area['closed'] = len(refs) >= 4 and refs[0] == refs[-1]
        area['incident_highways'] = [
            dict(id=w['id'], shared_nodes=sorted(set(refs).intersection(w['refs'])))
            for w in ways.values()
            if w['id'] != area['id'] and set(refs).intersection(w['refs'])
        ]
    return dict(areas=list(areas.values()), ways=list(ways.values()),
                nodes=list(nodes.values()), relations=relations)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ('audit', 'pbf', 'output'):
        p.add_argument('--' + arg, type=Path, required=True)
    args = p.parse_args()
    if args.output.exists():
        p.error('use a new output file')
    raw = args.audit.read_bytes()
    if hashlib.sha256(raw).hexdigest() != AUDIT_SHA:
        raise ValueError('source audit SHA mismatch')
    audit = json.loads(raw)
    ids = select_areas(audit)
    with args.pbf.open('rb') as f:
        if hashlib.file_digest(f, 'sha256').hexdigest() != PBF_SHA:
            raise ValueError('PBF SHA mismatch')
    result = extract(args.pbf, ids)
    result.update(pbf_sha256=PBF_SHA, network_sha256=NETWORK_SHA,
                  audit_sha256=AUDIT_SHA, production_changed=False,
                  obstacle_survey_complete=False)
    with args.output.open('x', encoding='utf8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(json.dumps(dict(areas=len(result['areas']), ways=len(result['ways']),
                          nodes=len(result['nodes']), relations=len(result['relations']),
                          production_changed=False), ensure_ascii=False))


if __name__ == '__main__':
    main()
