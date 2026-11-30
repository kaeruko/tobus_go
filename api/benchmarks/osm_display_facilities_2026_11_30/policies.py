"""Offline strict-first vs facility-first experiment on identical OSM-derived ODs.

--network --network-sha256 --inventory --coverage --output new.json.
Nearest bus points select diagnostic ODs only; never assign facility entrances.
"""
import argparse
import copy
import json
from pathlib import Path
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parents[3]/'api'))
from display_walk_geometry import DisplayWalkGeometry,load_network
from walking_access import haversine_m
from review import PRIORITIES


class FacilityFirstExperiment(DisplayWalkGeometry):
    def _access(self,point,facility_id=None):
        if facility_id is not None:
            return super()._access(point,facility_id)
        matches=self.facilities.matching(point)
        if len(matches)>1:
            return [],None
        if len(matches)==1:
            row=matches[0]
            return self.facilities.anchors(row),row['id']
        return super()._access(point)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('network','inventory','coverage','output'):
        p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--network-sha256',required=True)
    a=p.parse_args()
    if a.output.exists():
        p.error('use new output')
    net=load_network(a.network,a.network_sha256)
    baseline=DisplayWalkGeometry({k:v for k,v in net.items() if k!='facilities'})
    legacy_net=copy.deepcopy(net)
    for facility in legacy_net.get('facilities',{}).get('facilities',[]):
        facility.pop('access_policy',None)
        facility.pop('priority_points',None)
    strict=DisplayWalkGeometry(legacy_net); first=FacilityFirstExperiment(net)
    configured=DisplayWalkGeometry(net)
    data=json.loads(a.inventory.read_text(encoding='utf8'))
    if data['pbf_sha256']!=net['source']['sha256']:
        raise ValueError('source mismatch')
    coverage=json.loads(a.coverage.read_text(encoding='utf8'))['points']
    buses=[r for r in coverage if 'BusstopPole:' in r['id']]
    stations=[n for n in data['nodes'] if n['tags'].get('railway')=='station' and
              n['tags'].get('name','').split('〈')[0] in PRIORITIES]
    rows=[]
    for s in stations:
        targets=sorted(buses,key=lambda r:haversine_m(*s['point'],*r['point']))[:3]
        for b in targets:
            if haversine_m(*s['point'],*b['point'])>800:
                continue
            for start,end in ((b['point'],s['point']),(s['point'],b['point'])):
                row=dict(station=s['id'],name=s['tags']['name'],bus=b['id'],start=start,end=end)
                for name,service in [('baseline',baseline),('strict_first',strict),('facility_first',first),('configured',configured)]:
                    t=time.perf_counter();row[name]=service.geometry(start,end);row[name+'_ms']=(time.perf_counter()-t)*1000
                rows.append(row)
    bypass=[]
    for s in stations:
        matches=strict.facilities.matching(s['point'])
        anchors,facility=strict._access(tuple(s['point']))
        bypass.append(dict(station=s['id'],name=s['tags']['name'],facility_matches=[r['id'] for r in matches],
            access=anchors[0][1] if anchors else None,strict_bypasses_facility=bool(matches and anchors and facility is None)))
    out=dict(policy='diagnostic_only_facility_first_is_not_production_policy',network_sha256=a.network_sha256,
        rows=rows,stations=bypass,summary={name:dict(available=sum(r[name]['status']=='available' for r in rows),total=len(rows))
        for name in ('baseline','strict_first','facility_first','configured')})
    a.output.write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps(out['summary']))


if __name__=='__main__':
    main()
