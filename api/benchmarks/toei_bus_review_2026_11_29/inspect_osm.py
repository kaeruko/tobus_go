"""Inspect saved OSM XML without network; write reproducible maps and nearby ways.

python -X utf8 api/benchmarks/toei_bus_review_2026_11_29/inspect_osm.py --output .automation/toei-bus-review-2026-11-29
Distances are local planar approximations; they do not prove pedestrian access.
"""
import argparse
import json
import math
import xml.etree.ElementTree as ET
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


def main():
    from pathlib import Path
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);out=ap.parse_args().output
    rows=json.loads((out/'seven-stop-services.json').read_text(encoding='utf8'))
    plt.rcParams['font.family']='Yu Gothic'
    fig,axes=plt.subplots(4,2,figsize=(16,24));results=[]
    for row,ax in zip(rows,axes.flat):
        sid=row['GTFS乗り場ID'];root=ET.parse(out/f'osm-{sid}.osm').getroot()
        lat,lon=float(row['GTFS緯度']),float(row['GTFS経度'])
        def xy(la,lo):return ((lo-lon)*111195*math.cos(math.radians(lat)),(la-lat)*111195)
        def tags(el):return {t.attrib['k']:t.attrib['v'] for t in el.findall('tag')}
        nodes={n.attrib['id']:(float(n.attrib['lat']),float(n.attrib['lon'])) for n in root.findall('node')}
        def dist(a,b,p=(0,0)):
            dx,dy=b[0]-a[0],b[1]-a[1];t=max(0,min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/(dx*dx+dy*dy))) if dx or dy else 0
            return math.hypot(a[0]+t*dx-p[0],a[1]+t*dy-p[1])
        ways=[]
        for w in root.findall('way'):
            t=tags(w);h=t.get('highway');refs=[x.attrib['ref'] for x in w.findall('nd')]
            if not h or not all(x in nodes for x in refs):continue
            coords=[xy(*nodes[n]) for n in refs];d=min((dist(a,b) for a,b in zip(coords,coords[1:])),default=1e9)
            foot=h in ('footway','path','pedestrian','steps')
            color='#15955b' if foot else '#aaa';style='--' if h=='steps' else '-'
            ax.plot(*zip(*coords),color=color,lw=1.7 if foot else 2.5,linestyle=style,zorder=1)
            if d<70:
                item=dict(id=w.attrib['id'],version=w.attrib.get('version'),distance_gtfs_m=round(d,2),tags=t,refs=refs)
                ways.append(item)
                if foot and d<16:
                    mid=min(coords,key=lambda p:math.hypot(*p));ax.text(*mid,w.attrib['id'],fontsize=6,color='#08713e')
        stops=[]
        for n in root.findall('node'):
            t=tags(n)
            if t.get('highway')!='bus_stop':continue
            x,y=xy(*nodes[n.attrib['id']]);stops.append(dict(id=n.attrib['id'],coordinates=nodes[n.attrib['id']],tags=t,distance_gtfs_m=round(math.hypot(x,y),2)))
            ax.scatter(x,y,c='#222',s=28,marker='s');ax.annotate(n.attrib['id']+' '+t.get('name','')+' '+t.get('local_ref',''),(x,y),xytext=(4,4),textcoords='offset points',fontsize=7)
        od=xy(float(row['ODPT緯度']),float(row['ODPT経度']));ax.scatter(*od,c='#d94141',marker='x',s=90,zorder=4,label='ODPT/本番')
        ax.scatter(0,0,c='#1768d1',marker='+',s=110,zorder=5,label='GTFS');ax.plot([0,od[0]],[0,od[1]],color='#7954b8',lw=1)
        ax.set(xlim=(-130,130),ylim=(-130,130),title=sid+' '+row['停留所名'],xlabel='東方向 m',ylabel='北方向 m',aspect='equal');ax.grid(alpha=.15);ax.legend(fontsize=7)
        results.append(dict(id=sid,ways=sorted(ways,key=lambda x:x['distance_gtfs_m']),bus_stops=sorted(stops,key=lambda x:x['distance_gtfs_m'])))
    axes.flat[-1].axis('off');fig.suptitle('OSM徒歩接続調査：緑=歩行路、灰=車道（接続承認図ではない）',fontsize=16);fig.tight_layout(rect=(0,0,1,.98));fig.savefig(out/'seven-stop-osm.png',dpi=150)
    (out/'osm-nearby.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf8')
    for r in results:
        print(r['id'],'stops',[(s['id'],s['tags'].get('name'),s['distance_gtfs_m']) for s in r['bus_stops'][:3]])
        for w in r['ways'][:7]: print(' ',w['id'],w['distance_gtfs_m'],w['tags'])


if __name__=='__main__':main()
