"""Plot seven focus before/after paths and the full-area adoption inventory.
--candidate DIR --comparison DIR --inventory FILE --focus FILE --output NEW_DIR.
Uses saved OSM geometry only; no online map tiles or Places redistribution.
"""
import argparse
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'api'))
from display_walk_geometry import load_network
from tokyo_osm_walk import nearby_cells,unpack_tile


def main():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('candidate','comparison','inventory','focus','output'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args()
    if a.output.exists():p.error('use a new output directory')
    read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
    meta=read(a.candidate/'summary.json');net=load_network(a.candidate/'network.json.gz',meta['network_sha256'])
    data=read(a.inventory);rows=read(a.comparison/'rows.json');focus=read(a.focus)['stations']
    objects=read(a.candidate/'facilities-audit.json');groups=net['facilities']['groups']
    plt.rcParams['font.family']='Yu Gothic';a.output.mkdir(parents=True)
    def save(fig,name):
        fig.text(.02,.01,'© OpenStreetMap contributors — ODbL 1.0 — https://www.openstreetmap.org/copyright',fontsize=8)
        fig.tight_layout(rect=(0,.035,1,.94));fig.savefig(a.output/name,dpi=140);plt.close(fig)
    selections=[]
    for target in focus:
        group=next((g for g in groups if g.get('osm_relation',g.get('osm_object',{}).get('id'))==target['osm_relation']),None)
        if group is None:continue
        available=[r for r in rows if r['group']==group['id'] and r['after']['status']=='available']
        if not available:continue
        # Include a flagged side case, then prioritize a coordinate-method failure.
        row=max(available,key=lambda r:(r['opposite_center_flag'],r['before']['status']!='available',len(r['after']['points'])))
        selections.append(row)
        points=row['after']['points'];center=[sum(p[i] for p in points)/len(points) for i in (0,1)]
        ys=[p[0] for p in points];xs=[p[1] for p in points]
        span=max(max(ys)-min(ys),max(xs)-min(xs),.003)*.7
        fig,axes=plt.subplots(1,2,figsize=(13,6))
        segments=[];seen=set()
        for cell in nearby_cells(center,1500):
            raw=net['tiles'].get(cell)
            if raw:
                for s in unpack_tile(raw)[0]:
                    if (s.u,s.v) in seen:continue
                    seen.add((s.u,s.v));segments.append(s)
        for ax,key,label in zip(axes,['before','after'],['座標方式','明示施設方式（地上のみ）']):
            for s in segments:
                ax.plot([s.a[1],s.b[1]],[s.a[0],s.b[0]],color='#c4c9cd' if s.ground else '#dab5d5',lw=.6)
            response=row[key]
            if response.get('points'):
                yy,xx=zip(*response['points']);ax.plot(xx,yy,color='#187c52' if key=='after' else '#b96b2d',lw=3)
            ax.scatter([e['point'][1] for e in group['entrances']],[e['point'][0] for e in group['entrances']],c='#2676b0',s=14)
            ax.scatter(row['start'][1],row['start'][0],c='black',marker='s',s=40)
            ax.scatter(row['end'][1],row['end'][0],c='red',marker='*',s=70)
            ax.set(xlim=(center[1]-span,center[1]+span),ylim=(center[0]-span*.8,center[0]+span*.8),aspect=1.23,
                   title=label+' / '+response['status']);ax.ticklabel_format(useOffset=False);ax.grid(alpha=.15)
        fig.suptitle(target['name']+'：原点・施設代表点を移動せず、構内の線を追加しない')
        save(fig,str(target['osm_relation'])+'.png')
    (a.output/'selected-cases.json').write_text(json.dumps(selections,ensure_ascii=False,indent=2),encoding='utf8')
    ns={n['id']:n for n in data['nodes']};ws={w['id']:w for w in data['ways']}
    fig,ax=plt.subplots(figsize=(10,10))
    for status,color in [('held','#c48955'),('represented','#b6c0c9'),('adopted','#117c55')]:
        points=[]
        for rec in objects:
            if rec['status']!=status:continue
            if rec['osm_type']=='node' and rec['osm_id'] in ns:points.append(ns[rec['osm_id']]['point'])
            elif rec['osm_type']=='way' and rec['osm_id'] in ws:points.append(ws[rec['osm_id']]['polygon'][0])
            elif rec['selected']:points.append(ns[rec['selected'][0]]['point'])
        if points:
            ys,xs=zip(*points);ax.scatter(xs,ys,c=color,s=5,label=status,alpha=.7)
    ax.set(title='全カバー範囲：採用・上位施設に所属・保留（位置を持つ原本オブジェクト）',aspect=1.23)
    ax.legend();ax.grid(alpha=.2);save(fig,'full-area.png')


if __name__=='__main__':main()
