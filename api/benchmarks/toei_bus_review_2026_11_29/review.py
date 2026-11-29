"""Read-only Toei audit. Run from repo root; all evidence goes to --output.

python -X utf8 api/benchmarks/toei_bus_review_2026_11_29/review.py --output .automation/toei-bus-review-2026-11-29
Inputs: extracted input/, local-inventory.json, exact Nov 25 published graph.
"""
import argparse
import csv
import hashlib
import json
import math
import pickle
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'api'))


def sha(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def load(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))


def index(rows):
    result = {r['owl:sameAs']: r for r in rows}
    assert len(rows) == len(result), 'duplicate sameAs'
    return result


def seq(r):
    return [x['odpt:busstopPole'] for x in sorted(r['odpt:busstopPoleOrder'], key=lambda x: x['odpt:index'])]


def delta(a, b):
    return dict(added={k: b[k] for k in sorted(b.keys()-a.keys())},
                removed={k: a[k] for k in sorted(a.keys()-b.keys())},
                changed={k: dict(before=a[k], after=b[k]) for k in sorted(a.keys()&b.keys()) if a[k] != b[k]})


def distance(a, b):
    la, lo, lb, lob = map(math.radians, (*a, *b))
    return round(6371000*2*math.asin(math.sqrt(math.sin((lb-la)/2)**2+math.cos(la)*math.cos(lb)*math.sin((lob-lo)/2)**2)), 3)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--output', type=Path, required=True); args = ap.parse_args()
    out = args.output; inp = out/'input'
    def save(name, data):
        (out/name).write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n', encoding='utf8')
    for line in (inp/'SHA256SUMS.txt').read_text().splitlines():
        expected, name = line.split(None, 1); assert sha(inp/name.strip()) == expected
    current = load(ROOT/'api/config/toei_bus_static_release.json')
    old = json.loads(subprocess.check_output(['git','show','c1a083e:api/config/toei_bus_static_release.json'], encoding='utf8'))
    save('october-manifest.json', old)
    checks=[]
    for r in load(out/'all-worktree-odpt-inventory.json')['files']:
        if Path(r['path']).name.startswith('odpt_'):
            assert sha(Path(r['path'])) == r['sha256'], 'inventory file changed since audit'
            checks.append(dict(**r, current_match=r['sha256']==next(x['sha256'] for x in current['odpt_sources'] if x['filename']==Path(r['path']).name),
                               october_match=r['sha256']==next(x['sha256'] for x in old['odpt_sources'] if x['filename']==Path(r['path']).name)))
    for f in current['odpt_sources']:
        p=inp/'2026-11-27'/f['filename']; assert sha(p)==f['sha256']
    save('manifest-comparison.json', checks)
    poles=index(load(inp/'2026-11-27/odpt_BusstopPole.json'))
    patterns=index(load(inp/'2026-11-27/odpt_BusroutePattern.json'))
    matched=[]
    for r in checks:
        if not r['current_match']:continue
        path=Path(r['path']); rows=index(load(path))
        if path.name=='odpt_BusroutePattern.json':
            transform=lambda v:dict(sequence=seq(v),name=v.get('dc:title'),title=v.get('title'))
            target=patterns
        else:
            transform=lambda v:dict(coordinates=[v.get('geo:lat'),v.get('geo:long')],name=v.get('dc:title'),title=v.get('title'),kana=v.get('odpt:kana'))
            target=poles
        changes=delta({k:transform(v) for k,v in rows.items()},{k:transform(v) for k,v in target.items()})
        matched.append(dict(path=str(path),sameAs_diff=changes))
    save('matched-source-sameAs-diffs.json',matched)
    graph_path=ROOT/'.cache/tokyo-v3-release-20261125/app_data.pkl'
    graph_sha='074952198fe859eb32e8c455a2eaf54ae687a291fea14f2d78a59d47a86c8f86'
    assert graph_sha in (ROOT/'docs/tokyo-metro-gtfs-release-runbook.md').read_text()
    assert sha(graph_path)==graph_sha, 'refuse unverified pickle'
    with graph_path.open('rb') as f: data=pickle.load(f)
    g=data['G']; tm=data['TM']
    gp={n[1]:dict(lat=d['lat'],lon=d['lon'],name=d.get('name'),name_en=d.get('name_en')) for n,d in g.nodes(data=True)
        if n[0]=='phys' and n[1].startswith('odpt.BusstopPole:Toei.')}
    np={k:dict(lat=v['geo:lat'],lon=v['geo:long'],name=v.get('dc:title'),name_en=v.get('title',{}).get('en')) for k,v in poles.items()}
    pd=delta(gp,np)
    for d in pd['changed'].values():
        d['distance_m']=distance((d['before']['lat'],d['before']['lon']), (d['after']['lat'],d['after']['lon']))
    # Graph only carries poles used in patterns. Report unserved source poles separately.
    newseq={k:seq(v) for k,v in patterns.items()}; oldseq={k:v for k,v in tm.pattern_stops_map.items() if k.startswith('odpt.BusroutePattern:Toei.')}
    sd=delta(oldseq,newseq)
    route_sequences={(v['odpt:busroute'],tuple(newseq[k])) for k,v in patterns.items()}
    old_route_sequences={(k,tuple(s)) for k,v in tm.route_patterns_map.items() if k.startswith('odpt.Busroute:Toei.') for s in v}
    # Extract buspat identity from ride edges to cross-check TM's sequences.
    graph_edges={(a[1],b[1],d['line']) for a,b,d in g.edges(data=True) if d.get('mode')=='bus' and d.get('etype')=='ride'}
    new_edges={(a,b,'buspat:'+k) for k,s in newseq.items() for a,b in zip(s,s[1:])}
    save('production-pole-diff.json',pd);save('production-pattern-diff.json',sd)
    save('production-topology-diff.json',dict(graph_only=sorted(graph_edges-new_edges),nov27_only=sorted(new_edges-graph_edges),
        route_sequence_only_production=sorted(old_route_sequences-route_sequences),route_sequence_only_nov27=sorted(route_sequences-old_route_sequences)))
    summary=dict(graph_path=str(graph_path),graph_sha256=graph_sha,production_poles=len(gp),nov27_source_poles=len(np),
        pole_added=len(pd['added']),pole_removed=len(pd['removed']),pole_changed=len(pd['changed']),
        coordinate_changed=sum(d['distance_m']>0 for d in pd['changed'].values()),
        name_changed=sum(any(d['before'][k]!=d['after'][k] for k in ('name','name_en')) for d in pd['changed'].values()),
        production_patterns=len(oldseq),nov27_patterns=len(newseq),pattern_added=len(sd['added']),pattern_removed=len(sd['removed']),pattern_changed=len(sd['changed']),
        production_bus_ride_edges=len(graph_edges),nov27_bus_ride_edges=len(new_edges),graph_only_edges=len(graph_edges-new_edges),nov27_only_edges=len(new_edges-graph_edges),
        production_unique_route_sequences=len(old_route_sequences),nov27_unique_route_sequences=len(route_sequences),
        route_sequence_only_production=len(old_route_sequences-route_sequences),route_sequence_only_nov27=len(route_sequences-old_route_sequences),
        october_status='10月からの個別変更は未確定')
    save('production-summary.json',summary);print(json.dumps(summary,ensure_ascii=False,indent=2))
    details=[]
    for row in csv.DictReader((inp/'stop-coordinates.csv').open(encoding='utf-8-sig')):
        sid=row['GTFS乗り場ID']; base,num=map(int,sid.split('-'))
        matches=[k for k in poles if k.endswith(f'.{base}.{num}')];assert len(matches)==1; pid=matches[0]
        services=[]
        for k,s in newseq.items():
            for i,p in enumerate(s):
                if p==pid:
                    services.append(dict(pattern=k,route=patterns[k].get('dc:title'),direction=patterns[k].get('odpt:direction'),
                        previous=poles[s[i-1]]['dc:title'] if i else None,next=poles[s[i+1]]['dc:title'] if i+1<len(s) else None,
                        destination=poles[s[-1]]['dc:title'], next_coordinates=[poles[s[i+1]]['geo:lat'],poles[s[i+1]]['geo:long']] if i+1<len(s) else None))
        details.append(dict(**row,sameAs=pid,services=services,production=gp.get(pid)))
    save('seven-stop-services.json',details)


if __name__=='__main__': main()
