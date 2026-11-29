"""Aggregate local probes and explicit cost assumptions, never contact AWS.

python -X utf8 api/benchmarks/osm_display_lambda_2026_11_30/summarize.py
Reads preserved linux1 trials and Price List JSON; writes summary.json,
cost-model.json and the public OSM-only artifact-manifest.json. No overwrite of
raw samples, graph changes, stage changes or settings changes.
"""
import hashlib
import argparse
import json
import math
from pathlib import Path
import statistics
import subprocess

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
FOLDER = ROOT / '.automation/osm-display-lambda-2026-11-30'
OLD = ROOT / '.automation/osm-display-review-2026-11-29'


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf8')


def statistics_ms(values):
    values = sorted(values)
    return dict(n=len(values), min=min(values), median=statistics.median(values),
                p95=values[math.ceil(.95*len(values))-1], max=max(values))


def price(name):
    rows = read(FOLDER / name)['PriceList']
    assert len(rows)==1
    product = json.loads(rows[0])
    rates = [dimension for term in product['terms']['OnDemand'].values()
             for dimension in term['priceDimensions'].values() if dimension['beginRange']=='0']
    assert len(rates)==1
    return float(rates[0]['pricePerUnit']['USD'])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--preserved-worktree', type=Path,
                        help='Explicitly approved unrelated file -> SHA-256 snapshot; never ignored wholesale')
    args = parser.parse_args()
    trials = [read(path) for path in sorted(FOLDER.glob('linux1-*.json')) if not path.name.endswith('-group.json')]
    assert len(trials)==13 and all(row['passed'] for row in trials)
    summary = {}
    for memory in (512,1024):
        rows = [read(FOLDER/f'linux1-{memory}-cold{i}.json') for i in range(3)]
        summary[str(memory)] = dict(
            cold_after_ready_ms=statistics_ms([row['cold'][0]['milliseconds'] for row in rows]),
            container_start_to_first_ms=statistics_ms([row['start_to_first_result_ms'] for row in rows]),
            peak_process_rss_bytes=max(row['after']['memory']['VmHWM'] for row in rows),
            peak_cgroup_bytes=max(int(row['after']['memory']['memory.peak']) for row in rows),
            warm={str(count):statistics_ms([sample['milliseconds'] for row in rows
                for sample in row[f'warm_c{count}']['samples']]) for count in (1,8,16)},
            mixed_http_ms=statistics_ms([sample['milliseconds'] for row in rows for sample in row['mixed']]))
    parallel = read(FOLDER/'linux1-1024-parallel-cold2.json')
    rie = read(FOLDER/'linux1-1024-rie.json')
    env4 = [read(FOLDER/f'linux1-env4-{i}.json') for i in range(4)]
    summary.update(dict(passed_scenarios=len(trials),
        concurrent_same_process=dict(cold_ms=[row['milliseconds'] for row in parallel['cold']],
            counts=parallel['after']['loads'], peak_process_rss_bytes=parallel['after']['memory']['VmHWM']),
        rie=dict(cold_ms=rie['cold'][0]['milliseconds'],start_to_first_ms=rie['start_to_first_result_ms'],
            peak_process_rss_bytes=rie['after']['memory']['VmHWM']),
        independent_environments=dict(n=4,start_to_first_ms=statistics_ms([row['start_to_first_result_ms'] for row in env4]),
            per_environment_peak_rss_bytes=[row['after']['memory']['VmHWM'] for row in env4])))
    save(FOLDER/'summary.json',summary)
    rates = dict(compute_gb_second=price('pricing-lambda-compute.json'),
        request=price('pricing-lambda-requests.json'),http_api_request=price('pricing-http-api.json'))
    costs=[]
    # Planning inputs, not measured AWS billed durations. Cold includes Init.
    for count in (10000,100000,1000000):
        for cold_fraction in (.01,.10):
            average = .100*(1-cold_fraction)+2.000*cold_fraction
            for memory in (512,1024):
                amount=count*(memory/1024)*average*rates['compute_gb_second']+count*rates['request']
                costs.append(dict(monthly_requests=count,memory_mb=memory,cold_fraction=cold_fraction,
                    warm_ms=100,cold_ms=2000,average_seconds=average,lambda_usd=amount,
                    http_api_additional_usd=count*rates['http_api_request'],
                    existing_3008mb_proxy_minimum_additional_usd=count*(3008/1024)*average*rates['compute_gb_second']+count*rates['request']))
    save(FOLDER/'cost-model.json',dict(currency='USD',region='us-west-2',rates=rates,
        free_tier_applied=False,provisioned_concurrency=False,
        excludes=['tax','network egress','ECR image storage','CloudWatch logs/metrics','WAF/CloudFront','existing API cold init'],scenarios=costs))
    artifact=OLD/'baseline-network.json.gz'
    sha=hashlib.sha256(artifact.read_bytes()).hexdigest()
    assert sha=='747819f74d8742201fb3b3e34ed6f53b5deac547b98baaf618e47d647ba3780d'
    config=read(OLD/'coverage-config.json')
    manifest=dict(schema='osm_display_artifact_manifest/v1',artifact=dict(filename='network.json.gz',bytes=artifact.stat().st_size,sha256=sha,
        format='display_walk_geometry/v1',deployment_path=f'/opt/osm-display/{sha}/network.json.gz'),
        source={key:config[key] for key in ('source_url','source_date','sha256','bounds')},
        license=dict(spdx='ODbL-1.0',attribution='© OpenStreetMap contributors',
            attribution_url='https://www.openstreetmap.org/copyright',
            license_url='https://opendatacommons.org/licenses/odbl/1-0/',
            derivative_database=True,public_distribution_url=None,public_distribution_ready=False),
        builder=dict(python='3.12.10',osmium='4.3.2',git_revision='221baeca272a46199db1fc26628196e5710db955',
            validated_revision='68c80b8b832569cc40b204b436e6868c074dc07b',
            command='api/build_display_walk_network.py --config <pinned-config> --output <new-artifact>',
            compiler_sha256=hashlib.sha256((ROOT/'api/tokyo_osm_build.py').read_bytes()).hexdigest()),
        contains_transit_graph=False,public_release_gate='Set ODbL distribution URL, retain notices, validate SHA and schema before serving')
    save(HERE/'artifact-manifest.json',manifest)
    assert subprocess.check_output(['git','branch','--show-current'],cwd=ROOT).strip()==b'main'
    assert subprocess.check_output(['git','diff','--cached','--binary'],cwd=ROOT)==(FOLDER/'staged-before.patch').read_bytes()
    changed = subprocess.check_output(['git','diff','--name-only'],cwd=ROOT).decode().splitlines()
    preserved = read(args.preserved_worktree) if args.preserved_worktree else {}
    assert set(changed)==set(preserved), 'Unexpected tracked changes outside the approved snapshot'
    assert all(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==sha for name,sha in preserved.items()), 'Preserved worktree content changed'
    protected=read(OLD/'protected-before.json')
    assert all(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==sha for name,sha in protected.items())
    save(FOLDER/'preservation.json',dict(main=True,staged18_unchanged=True,protected_files_unchanged=True,
        existing_tracked_files_unchanged=not changed,preserved_external_changes=list(preserved),
        preserved_external_content_unchanged=True,
        head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT).decode().strip()))
    print(json.dumps(summary,indent=2))


if __name__=='__main__':
    main()
