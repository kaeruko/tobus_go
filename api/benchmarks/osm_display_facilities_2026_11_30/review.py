"""Render offline OSM facility review maps and conservative manifest proposals.

Input inventory is created by inventory.py from the pinned PBF. A proposal
requires a named station building, a closed valid outer ring, and entrances
sharing actual building nodes with exact ground-network node identity. It is
still a proposal until its saved map and source objects have been reviewed.
No bounding boxes or nearby unrelated entrances become facility polygons.
"""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'api'))
from display_walk_facilities import _polygon, contains, validate_manifest, validate_entrances
from display_walk_geometry import load_network
from tokyo_osm_walk import nearby_cells, unpack_tile

PRIORITIES = ['池袋', '新橋', '浅草', '押上', '東京', '新宿', '渋谷']


def main():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('inventory', 'network', 'output'):
        p.add_argument('--'+name, type=Path, required=True)
    p.add_argument('--network-sha256', required=True)
    a = p.parse_args()
    if a.output.exists():
        p.error('use new output directory')
    data = json.loads(a.inventory.read_text(encoding='utf8'))
    net = load_network(a.network, a.network_sha256)
    if data['pbf_sha256'] != net['source']['sha256'] or data['network_sha256'] != a.network_sha256:
        raise ValueError('inventory/network mismatch')
    a.output.mkdir(parents=True)
    entries = {e['id']: e for e in data['entrances']}
    proposals, rejected = [], []
    for way in data['ways']:
        t = way['tags']
        # Require explicit station building classification and name, not an
        # arbitrary nearby shop or a station symbol's rectangular envelope.
        if t.get('building') != 'train_station' or not t.get('name'):
            continue
        try:
            ring = _polygon(way['polygon'], net['bounds'])
        except ValueError as error:
            rejected.append(dict(way=way['id'], reason=str(error)))
            continue
        linked = [entries[n] for n in way['refs'] if n in entries and entries[n]['ground_node_present']]
        if not linked:
            rejected.append(dict(way=way['id'], name=t.get('name'), reason='no_shared_ground_entrance'))
            continue
        proposals.append(dict(id='osm-way-'+str(way['id']), polygon=way['polygon'],
            evidence_url=f'https://www.openstreetmap.org/way/{way["id"]}',
            entrances=[dict(node=e['id'], point=e['point'],
                evidence_url=f'https://www.openstreetmap.org/node/{e["id"]}') for e in {e['id']:e for e in linked}.values()]))
    manifest = dict(schema='display_walk_facilities/v1', osm_source_sha256=data['pbf_sha256'], facilities=proposals)
    if proposals:
        validate_manifest(net, manifest)
        validate_entrances(net, manifest)
    (a.output/'manifest-proposal.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8')
    plt.rcParams['font.family'] = 'Yu Gothic'
    priorities = []
    for name in PRIORITIES:
        stations = [n for n in data['nodes'] if n['tags'].get('railway') == 'station' and
                    n['tags'].get('name', '').split('〈')[0] == name]
        if not stations:
            priorities.append(dict(name=name, stations=[], reason='no_exact_station_name'))
            continue
        center = stations[0]['point']
        near = lambda pt: abs(pt[0]-center[0]) < .008 and abs(pt[1]-center[1]) < .009
        local_entries = [e for e in entries.values() if near(e['point'])]
        local_ways = [w for w in data['ways'] if any(near(x) for x in w['polygon'])]
        relation_ids = {r for e in local_entries for r in e['relations']}
        relations = [r for r in data['relations'] if r['id'] in relation_ids]
        row = dict(name=name, stations=stations, entrances=local_entries, ways=local_ways, relations=relations)
        priorities.append(row)
        fig, ax = plt.subplots(figsize=(11,11))
        seen = set()
        for cell in nearby_cells(center, 1200):
            tile = net['tiles'].get(cell)
            if tile is None:
                continue
            for seg in unpack_tile(tile)[0]:
                key = (seg.u, seg.v)
                if key in seen:
                    continue
                seen.add(key)
                ax.plot([seg.a[1],seg.b[1]], [seg.a[0],seg.b[0]],
                        color='#bbbbbb' if seg.ground else '#d5b2dd', linewidth=.6, zorder=1)
        for w in local_ways:
            ys,xs = zip(*w['polygon'])
            ax.plot(xs,ys,color='#2474ac',linewidth=1.5,zorder=2)
            ax.annotate(str(w['id'])+' '+w['tags'].get('name',''),(xs[0],ys[0]),fontsize=7)
        for e in local_entries:
            y,x=e['point'];ground=e['ground_node_present']
            ax.scatter(x,y,c='#09844b' if ground else '#d8423b',s=15,zorder=3)
            ax.annotate(str(e['id'])+' '+e['tags'].get('ref',''),(x,y),fontsize=6)
        for s in stations:
            ax.scatter(s['point'][1],s['point'][0],marker='*',s=70,c='black',zorder=4)
        ax.set(xlim=(center[1]-.009,center[1]+.009),ylim=(center[0]-.008,center[0]+.008),
            title=name+' — OSM施設・入口と既存表示網\n緑=地上ノードあり / 赤=なし / 紫=非地上 / 青=施設範囲',
            xlabel='Longitude',ylabel='Latitude',aspect=1.23)
        ax.grid(alpha=.15)
        fig.text(.02,.01,'© OpenStreetMap contributors — ODbL 1.0 — https://www.openstreetmap.org/copyright',fontsize=8)
        fig.tight_layout(rect=(0,.025,1,1));fig.savefig(a.output/(name+'.png'),dpi=140);plt.close(fig)
    (a.output/'priority-review.json').write_text(json.dumps(priorities,ensure_ascii=False,indent=2),encoding='utf8')
    (a.output/'rejected.json').write_text(json.dumps(rejected,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps(dict(proposals=len(proposals), rejected=len(rejected), priority=[dict(name=r['name'],
        stations=len(r['stations']), entrances=len(r.get('entrances',[])), ground=sum(e['ground_node_present'] for e in r.get('entrances',[]))) for r in priorities]),ensure_ascii=False))


if __name__ == '__main__':
    main()
