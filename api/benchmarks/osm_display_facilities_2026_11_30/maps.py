"""Offline before/after maps from saved exact benchmark results.

--evidence DIRECTORY --network --network-sha256 --output NEW_DIRECTORY.
Ikebukuro figure contains local diagnostic Places points: do not publish it as
redistributable facility data. Shimbashi figure uses only OSM/ODPT coordinates.
"""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[3]/'api'))
from display_walk_geometry import load_network
from tokyo_osm_walk import nearby_cells,unpack_tile


def main():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('evidence','network','output'):
        p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--network-sha256',required=True)
    a=p.parse_args()
    if a.output.exists():
        p.error('use new directory')
    a.output.mkdir(parents=True)
    net=load_network(a.network,a.network_sha256)
    plt.rcParams['font.family']='Yu Gothic'
    def roads(ax,center,dx=.003,dy=.003):
        seen=set()
        for key in nearby_cells(center,600):
            raw=net['tiles'].get(key)
            if raw is None:continue
            for seg in unpack_tile(raw)[0]:
                if (seg.u,seg.v) in seen:continue
                seen.add((seg.u,seg.v))
                ax.plot([seg.a[1],seg.b[1]],[seg.a[0],seg.b[0]],c='#bbb' if seg.ground else '#d5b2dd',lw=.7)
        ax.set(xlim=(center[1]-dx,center[1]+dx),ylim=(center[0]-dy,center[0]+dy),aspect=1.23)
        ax.ticklabel_format(useOffset=False);ax.grid(alpha=.15)
    def save(fig,name):
        fig.text(.02,.01,'© OpenStreetMap contributors — ODbL 1.0 — https://www.openstreetmap.org/copyright',fontsize=8)
        fig.tight_layout(rect=(0,.025,1,.96));fig.savefig(a.output/name,dpi=140);plt.close(fig)
    cases=json.loads((a.evidence/'local-diagnostic-cases.json').read_text(encoding='utf-8-sig'))
    radius=json.loads((a.evidence/'baseline/radius.json').read_text(encoding='utf8'))
    fig,axes=plt.subplots(2,2,figsize=(13,13))
    for ax,row in zip(axes.flat,radius):
        roads(ax,cases[0]['end'])
        for k,color in [('start','#1d6eaf'),('end','#c52a27')]:
            point=cases[0][k];ax.scatter(point[1],point[0],c=color,s=45,marker='x',zorder=4,label=k)
            projections=row[k+'_projections']
            for projection in projections:
                y,x=projection['foot'];ax.scatter(x,y,c=color,s=9,zorder=3,alpha=.5)
            if projections:
                y,x=projections[0]['foot'];ax.scatter(x,y,c=color,s=70,marker='*',zorder=5)
        ax.set_title(f"{row['radius_m']}m: 候補 {row['start_candidates']}/{row['end_candidates']} — 経路なし")
        ax.legend()
    fig.suptitle('池袋：投影候補比較（候補点は入口の確認を意味しない・検証限定）')
    save(fig,'ikebukuro-radius-local-only.png')
    policy=json.loads((a.evidence/'policies-exact.json').read_text(encoding='utf8'))
    changed=next(r for r in policy['rows'] if r['baseline']['status']!='available' and r['configured']['status']=='available')
    (a.output/'selected-case.json').write_text(json.dumps(changed,ensure_ascii=False,indent=2),encoding='utf8')
    center=changed['end'] if changed['end'][0]>35.666 else changed['start']
    center=[(changed['start'][i]+changed['end'][i])/2 for i in range(2)]
    fig,axes=plt.subplots(1,2,figsize=(14,7))
    for ax,key,title in zip(axes,['baseline','configured'],['従来15m優先：経路未取得','明示的な確認済み入口優先：地上部分を表示']):
        roads(ax,center)
        for point,color in [(changed['start'],'#1d6eaf'),(changed['end'],'#c52a27')]:
            ax.scatter(point[1],point[0],s=50,c=color,marker='x',zorder=4)
        line=changed[key].get('points')
        if line:
            ys,xs=zip(*line);ax.plot(xs,ys,c='#07844a',lw=3,zorder=3)
        ax.set_title(title)
    fig.suptitle('新橋：同一OSM駅点・バス停点の比較（構内経路は描かない）')
    save(fig,'shimbashi-before-after.png')


if __name__=='__main__':main()
