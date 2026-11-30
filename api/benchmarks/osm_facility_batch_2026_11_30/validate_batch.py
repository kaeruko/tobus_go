"""Measure every adopted catalog facility and retain all source-object outcomes.

--candidate DIR --baseline FILE --baseline-sha256 SHA --coverage FILE
--previous DIR --focus FILE --output NEW_DIR. Focus is test data, not policy.
Every facility: closest two 15m-snappable actual bus poles within 800m, both
directions at the first OSM representative. Seven focus cases: up to 15 poles,
all representatives. Held sources remain explicit unexposed/NA, never fallback.
"""
import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import statistics
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'api'))
sys.path.insert(0,str(ROOT/'api/benchmarks/osm_display_ground_2026_11_30'))
from validate import ground_audit
from display_walk_geometry import load_network
from benchmarks.osm_facility_batch_2026_11_30.review_batch import GroundOnlyFacilityTrial
from walking_access import haversine_m
from tokyo_osm_walk import snap


def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def stats(xs):
    return dict(median=statistics.median(xs),p95=sorted(xs)[int((len(xs)-1)*.95)],max=max(xs)) if xs else None


def main():
    import psutil
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('candidate','baseline','coverage','previous','focus','output'):p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--baseline-sha256',required=True)
    a=p.parse_args()
    if a.output.exists():p.error('use a new output directory')
    started=time.perf_counter();metadata=read(a.candidate/'summary.json')
    oldnet=load_network(a.baseline,a.baseline_sha256)
    net=load_network(a.candidate/'network.json.gz',metadata['network_sha256'])
    assert oldnet['tiles']==net['tiles'] and oldnet['source']==net['source'],'source tiles changed'
    before,after=GroundOnlyFacilityTrial(oldnet),GroundOnlyFacilityTrial(net)
    coverage=read(a.coverage)['points']
    buses=[r for r in coverage if r['id'].startswith('odpt.BusstopPole:')]
    connected=[b for b in buses if snap(oldnet,b['point']) is not None]
    focus={r['osm_relation'] for r in read(a.focus)['stations']}
    rows=[];summary=[];profiles=[];extra=[];objects=read(a.candidate/'facilities-audit.json')
    sources={r['id']:r for r in objects}
    for group in net['facilities']['groups']:
        gid=group['id'];obj=group.get('osm_relation',group.get('osm_object',{}).get('id'))
        is_focus=obj in focus and (group.get('osm_object',{}).get('type','relation')=='relation')
        points=group['station_points']
        center=[statistics.mean(x['point'][i] for x in points) for i in (0,1)]
        nearby=sorted((b for b in connected if haversine_m(*center,*b['point'])<=800),
            key=lambda b:(haversine_m(*center,*b['point']),b['id']))[:15 if is_focus else 2]
        samples=points if is_focus else points[:1]
        local=[]
        for station in samples:
            for bus in nearby:
                for direction in ('to_facility','from_facility'):
                    start,end=(bus['point'],station['point']) if direction=='to_facility' else (station['point'],bus['point'])
                    kwargs={('end_facility_id' if direction=='to_facility' else 'start_facility_id'):gid}
                    tick=time.perf_counter();old=before.geometry(start,end);old_ms=(time.perf_counter()-tick)*1000
                    tick=time.perf_counter();new=after.geometry(start,end,**kwargs);new_ms=(time.perf_counter()-tick)*1000
                    tick=time.perf_counter();warm=after.geometry(start,end,**kwargs);warm_ms=(time.perf_counter()-tick)*1000
                    assert warm==new,'cache altered response'
                    missing=ground_audit(net,new.get('points',[]))
                    assert not missing,'non-ground path'
                    entry=None;opposite=False
                    if new['status']=='available':
                        access=new['endpoint_access'][1 if direction=='to_facility' else 0]
                        assert access['facility_id']==gid,'wrong facility ID'
                        entry=next((e for e in group['entrances'] if e['node']==access['osm_node_id']),None)
                        assert entry is not None,'unapproved entrance'
                        opposite=sum((bus['point'][i]-center[i])*(entry['point'][i]-center[i]) for i in (0,1))<0
                    row=dict(group=gid,name=group['name'],station_node=station['node'],bus=bus['id'],
                        direction=direction,start=start,end=end,**kwargs,before=old,after=new,
                        ms=dict(before=old_ms,after=new_ms,warm=warm_ms),non_ground=missing,
                        entrance=entry['node'] if entry else None,opposite_center_flag=opposite)
                    rows.append(row);local.append(row)
                    if new['status']=='available' and is_focus:
                        extra.append(dict(id=f'{gid}/{station["node"]}/{bus["id"]}/{direction}',start=start,end=end,**kwargs))
        summary.append(dict(id=gid,name=group['name'],focus=is_focus,entrances=len(group['entrances']),
            cases=len(local),before=dict(Counter(r['before']['status'] for r in local)),
            after=dict(Counter(r['after']['status'] for r in local)),
            lost_coordinate_success=sum(r['before']['status']=='available' and r['after']['status']!='available' for r in local),
            opposite_center_flags=sum(r['opposite_center_flag'] for r in local),
            ms={mode:stats([r['ms'][mode] for r in local]) for mode in ('before','after','warm')},
            no_sample_reason=None if local else 'no_15m_connected_bus_pole_within_800m'))
        if is_focus and nearby:
            for mode,path,digest,profile in [('coordinate',a.baseline,a.baseline_sha256,'coordinate'),
                ('candidate',a.candidate/'network.json.gz',metadata['network_sha256'],gid)]:
                command=[sys.executable,'-X','utf8',str(ROOT/'api/benchmarks/osm_seven_stations_2026_11_30/validate.py'),
                    '--candidate',str(path),'--candidate-sha256',digest,'--profile',profile,
                    '--point',*map(str,points[0]['point']),'--bus',*map(str,nearby[0]['point'])]
                run=subprocess.run(command,capture_output=True,text=True,encoding='utf8',check=True)
                profiles.append(dict(group=gid,mode=mode,**json.loads(run.stdout)))
        print(f'{len(summary)}/{len(net["facilities"]["groups"])} {gid} {len(local)} cases',flush=True)
    regression={}
    endpoints=read(a.previous/'compared-exact/endpoints.json')
    regression['endpoints']=dict(total=len(endpoints),changed=sum(before._access(tuple(r['point']))!=after._access(tuple(r['point'])) for r in endpoints))
    for name,cases in [('real_walks',read(a.previous/'compared-exact/walks.json')),
        ('saved_ods',read(a.previous/'policies-exact.json')['rows']),
        ('original_explicit_30',read(ROOT/'.automation/osm-facility-ground-review-2026-11-30/local-explicit-group-cases.json'))]:
        changed=0;counts=Counter()
        for row in cases:
            kwargs={k:row[k] for k in ('start_facility_id','end_facility_id') if row.get(k)}
            old=before.geometry(row['start'],row['end'],**kwargs);new=after.geometry(row['start'],row['end'],**kwargs)
            changed+=old!=new;counts[new['status']]+=1
        regression[name]=dict(total=len(cases),changed=changed,statuses=dict(counts))
    assert not any(r['changed'] for r in regression.values()),'existing walking regression'
    by_catalog={s['id']:s for s in summary}
    for record in objects:
        target=record.get('catalog_id')
        if record['status']=='represented':target=sources[record['represented_by']].get('catalog_id')
        measured=by_catalog.get(target)
        record['route_metrics']=measured
        record['route_not_measured_reason']=None if measured else 'explicit_access_not_adopted'
    totals=dict(before=dict(Counter(r['before']['status'] for r in rows)),after=dict(Counter(r['after']['status'] for r in rows)))
    report=dict(facilities=len(summary),sampled_facilities=sum(bool(s['cases']) for s in summary),
        cases=len(rows),totals=totals,non_ground_legs=0,wrong_facility_ids=0,unapproved_entrances=0,
        opposite_center_flags=sum(r['opposite_center_flag'] for r in rows),regression=regression,
        bus_poles=len(buses),strict_15m_connected_bus_poles=len(connected),
        ms={mode:stats([r['ms'][mode] for r in rows]) for mode in ('before','after','warm')},
        seconds=time.perf_counter()-started,rss_bytes=psutil.Process().memory_info().rss,
        inputs=[dict(path=str(x),sha256=sha(x)) for x in (a.candidate/'network.json.gz',a.coverage,a.focus)],
        limitations=['Structural OSM checks, not field certification of every entrance',
            'Opposite-center flags require review; not automatically wrong exits',
            'Unsampled facilities are NA, not successes', 'Local profiles are not AWS cold/p99 guarantees'])
    a.output.mkdir(parents=True)
    for name,value in [('summary',report),('facilities',summary),('all-objects',objects),('rows',rows),('profiles',profiles),('focus-successful-cases',extra)]:
        (a.output/(name+'.json')).write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf8')
    with (a.output/'all-facilities.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f);writer.writerow(['id','category','status','reasons','entrances','catalog_id','cases','available'])
        for r in objects:
            s=r['route_metrics'];writer.writerow([r['id'],r['category'],r['status'],';'.join(r['reasons']),len(r['selected']),
                s['id'] if s else '',s['cases'] if s else '',s['after'].get('available',0) if s else ''])
    print(json.dumps(report,ensure_ascii=False))


if __name__=='__main__':main()
