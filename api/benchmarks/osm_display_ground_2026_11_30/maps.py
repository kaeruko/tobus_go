"""Draw saved before/after ground paths and actual station multipolygon areas.

--evidence --network --network-sha256 --output NEW_DIRECTORY. Uses only saved
OSM/ODPT geometry, not Places points or map tiles from a network provider.
"""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'api'))
from display_walk_geometry import load_network
from tokyo_osm_walk import nearby_cells, unpack_tile


def main():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('evidence', 'network', 'output'):
        p.add_argument('--' + name, type=Path, required=True)
    p.add_argument('--network-sha256', required=True)
    a = p.parse_args()
    if a.output.exists():
        p.error('use new output directory')
    a.output.mkdir(parents=True)
    net = load_network(a.network, a.network_sha256)
    plt.rcParams['font.family'] = 'Yu Gothic'
    def roads(ax, center, delta=.0025):
        seen = set()
        for key in nearby_cells(center, 800):
            raw = net['tiles'].get(key)
            if raw is None:
                continue
            for seg in unpack_tile(raw)[0]:
                if (seg.u, seg.v) in seen:
                    continue
                seen.add((seg.u, seg.v))
                ax.plot([seg.a[1], seg.b[1]], [seg.a[0], seg.b[0]],
                        c='#bbb' if seg.ground else '#d1a8da', lw=.7, zorder=1)
        ax.set(xlim=(center[1]-delta, center[1]+delta),
               ylim=(center[0]-delta*.8, center[0]+delta*.8), aspect=1.23)
        ax.ticklabel_format(useOffset=False); ax.grid(alpha=.15)
    def save(fig, name):
        fig.text(.02, .01, '© OpenStreetMap contributors — ODbL 1.0 — https://www.openstreetmap.org/copyright', fontsize=8)
        fig.tight_layout(rect=(0, .03, 1, .95)); fig.savefig(a.output/name, dpi=140); plt.close(fig)
    rows = json.loads((a.evidence/'comparison/policies.json').read_text(encoding='utf8'))
    case = next(r for r in rows if r['before'] != r['after'])
    (a.output/'selected-case.json').write_text(json.dumps(case, ensure_ascii=False, indent=2), encoding='utf8')
    center = [sum(p[i] for p in (case['start'], case['end']))/2 for i in (0, 1)]
    fig, axes = plt.subplots(1, 2, figsize=(14, 7))
    for ax, key, title in zip(axes, ('before', 'after'),
            ('前回候補：入口は地上、経路に地下を含む', '修正候補：地上フラグの区間だけで経路取得')):
        roads(ax, center)
        line = case[key]['points']; ys, xs = zip(*line)
        ax.plot(xs, ys, c='#af3592' if key=='before' else '#07844a', lw=3, zorder=3)
        ax.scatter(xs[0], ys[0], c='black', marker='s', s=40, zorder=4)
        ax.scatter(xs[-1], ys[-1], c='black', marker='*', s=70, zorder=4)
        ax.set_title(title)
    fig.suptitle('新橋737.5 ⇄ JR駅代表点：構内部分を足さず、地下の近道を除外')
    save(fig, 'shimbashi-ground-before-after.png')
    features = json.loads((a.evidence/'areas/areas.geojson').read_text(encoding='utf8'))['features']
    inventory = json.loads((a.evidence/'inventory-with-areas/inventory.json').read_text(encoding='utf8'))
    entries = {e['id']: e for e in inventory['entrances']}
    fig, axes = plt.subplots(1, 2, figsize=(14, 7))
    for ax, rid in zip(axes, (4853211, 4856156)):
        feature = next(f for f in features if f['properties']['osm_relation']==rid)
        points = [p for poly in feature['geometry']['coordinates'] for ring in poly for p in ring]
        center = [sum(p[1] for p in points)/len(points), sum(p[0] for p in points)/len(points)]
        roads(ax, center, .003)
        for poly in feature['geometry']['coordinates']:
            for i, ring in enumerate(poly):
                xs, ys = zip(*ring); ax.plot(xs, ys, c='#246fa6' if i==0 else '#d57f14', lw=2, zorder=3)
        for nid in feature['properties']['shared_ground_entrances']:
            entry = entries[nid]; y, x = entry['point']
            hotel = entry['tags'].get('railway') != 'train_station_entrance'
            ax.scatter(x, y, c='#cb3b32' if hotel else '#07844a', s=40, zorder=4)
            ax.annotate(str(nid), (x, y), fontsize=8)
        ax.set_title(feature['properties']['tags'].get('name', str(rid)))
    fig.suptitle('OSM原本の施設multipolygon（未承認候補）：赤は駅入口と自動採用できない入口')
    save(fig, 'facility-areas-review.png')
    group_comparison=a.evidence/'group-comparison/explicit.json'
    if group_comparison.exists():
        rows=json.loads(group_comparison.read_text(encoding='utf8'))
        case=next(r for r in rows if r['id']=='odpt.BusstopPole:Toei.IkebukuroStationHigashiguchi.87.11')
        line=case['after']['points']
        center=[sum(p[i] for p in line)/len(line) for i in (0,1)]
        fig,axes=plt.subplots(1,2,figsize=(14,7))
        for ax,title,draw in zip(axes,('座標のみ：徒歩表示未取得','駅全体を明示指定：地上出入口まで表示'),(False,True)):
            roads(ax,center,.002)
            ax.scatter(line[0][1],line[0][0],c='black',marker='s',s=40,zorder=4)
            if draw:
                ys,xs=zip(*line);ax.plot(xs,ys,c='#07844a',lw=3,zorder=3)
                ax.scatter(xs[-1],ys[-1],c='black',marker='*',s=75,zorder=4)
                nid=case['after']['endpoint_access'][1]['osm_node_id']
                ax.annotate('OSM '+str(nid),(xs[-1],ys[-1]),fontsize=8)
            ax.set_title(title)
        fig.suptitle('都営バス池袋駅東口87.11 → 池袋駅全体：駅の検索点への直線・構内線は足さない')
        save(fig,'ikebukuro-explicit-group.png')


if __name__ == '__main__':
    main()
