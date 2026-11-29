"""Fetch public operator/OSM evidence; no credentials. Run after review.py.

python -X utf8 api/benchmarks/toei_bus_review_2026_11_29/fetch_evidence.py --output .automation/toei-bus-review-2026-11-29
Stores exact bytes, URL, UTC time and hash per response. Existing files are reused.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import urllib.request
from bs4 import BeautifulSoup


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);args=ap.parse_args();out=args.output
    rows=json.loads((out/'seven-stop-services.json').read_text(encoding='utf8'))
    jobs=[]
    for row in rows:
        base,num=map(int,row['GTFS乗り場ID'].split('-'));sid=row['GTFS乗り場ID']
        jobs.append((f'official-{sid}-approaching.html',f'https://tobus.jp/sp/blsys/approaching?ln=ja&stopcode={base}'))
        routecode={'2331-01':85,'0690-05':45,'0608-04':161,'1355-02':280,'2214-01':86,'1291-01':55,'1133-02':116}[sid]
        for kind, endpoint in [('detail','stop'),('map','stop/map')]:
            jobs.append((f'official-{sid}-{kind}.html',f'https://tobus.jp/sp/blsys/{endpoint}?ln=ja&routecode={routecode}&stopid={base}&poleno={num}'))
        jobs.append((f'official-{sid}-poles.html',f'https://tobus.jp/sp/blsys/pole/busstoplist?ln=ja&stopid={base}'))
        for variant in ['map','valid-map']:
            existing=out/f'official-{sid}-{variant}.html'
            if existing.exists():
                soup=BeautifulSoup(existing.read_text(encoding='utf8'),'html.parser')
                for el in soup.select('[data-map="route"]'):
                    jobs.append((f'official-{sid}-{variant}-route-xhr.json','https://tobus.jp'+el['data-url']+'&'+el['data-param']))
        if sid in ['0608-04','1291-01']:
            valid_num={'0608-04':1,'1291-01':2}[sid]
            jobs.append((f'official-{sid}-valid-map.html',f'https://tobus.jp/sp/blsys/stop/map?ln=ja&routecode={routecode}&stopid={base}&poleno={valid_num}'))
        lat,lon=float(row['GTFS緯度']),float(row['GTFS経度'])
        bbox=f'{lon-.0025},{lat-.0020},{lon+.0025},{lat+.0020}'
        jobs.append((f'osm-{sid}.osm',f'https://api.openstreetmap.org/api/0.6/map?bbox={bbox}'))
    # Route 51 and master 1574 were read from the saved stop 690 pole-list response.
    jobs.extend([
        ('official-0690-05-poles-xhr.json','https://tobus.jp/sp/blsys/pole/busstoplist?ln=ja&stopid=690'),
        ('official-0690-05-nishiki18-route-xhr.json','https://tobus.jp/sp/blsys/route/jsonmap?ln=ja&routeid=51&stopid=1574'),
    ])
    def fetch(job):
        name,url=job;p=out/name;meta=p.with_suffix(p.suffix+'.json')
        if p.exists() and meta.exists():return json.loads(meta.read_text())
        legacy=p.with_suffix(p.suffix+'.meta')
        if p.exists() and legacy.exists():
            result=json.loads(legacy.read_text());result.update(path=name,status=200,bytes=p.stat().st_size)
            assert hashlib.sha256(p.read_bytes()).hexdigest()==result['sha256']
            meta.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
            return result
        result=dict(path=name,url=url,fetched_at=datetime.now(timezone.utc).isoformat())
        try:
            headers={'User-Agent':'ToeiGo-stop-review/1.0 (read-only research)'}
            if '-xhr.' in name:headers['X-Requested-With']='XMLHttpRequest'
            req=urllib.request.Request(url,headers=headers)
            with urllib.request.urlopen(req,timeout=45) as response:
                data=response.read();p.write_bytes(data);result.update(status=response.status,bytes=len(data),sha256=hashlib.sha256(data).hexdigest())
        except Exception as e: result['error']=str(e)
        meta.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
        return result
    with ThreadPoolExecutor(max_workers=4) as pool: results=list(pool.map(fetch,jobs))
    (out/'web-evidence-index.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps(results,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
