"""Read-only AWS audit; never requests environment variable values.

python -X utf8 api/benchmarks/osm_display_lambda_2026_11_30/inventory.py --directory NEW_EVIDENCE_DIR
Uses the current CLI profile, verifies the repository's expected account, and
queries only the existing Tokyo Lambda in us-west-2. A failed call stops the
audit; no alternate profile, credential source, region, or resource is tried.
"""
import argparse
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[3]
REGION = 'us-west-2'
FUNCTION = 'toeigo-api'
ALLOWED = {('sts','get-caller-identity'), ('lambda','get-function-configuration'),
           ('lambda','get-function-url-config'), ('lambda','get-function-concurrency'),
           ('lambda','get-function'), ('cloudwatch','get-metric-data')}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--directory',type=Path,required=True)
    folder=parser.parse_args().directory
    folder.mkdir(parents=True,exist_ok=False)
    commands=[]
    def aws(*args):
        assert tuple(args[:2]) in ALLOWED
        commands.append(list(args))
        result=subprocess.run(['aws',*args,'--output','json'],capture_output=True,text=True,encoding='utf8')
        if result.returncode:
            (folder/'error.txt').write_text(result.stderr,encoding='utf8')
            raise RuntimeError('Read-only call failed: '+' '.join(args[:2]))
        return json.loads(result.stdout) if result.stdout.strip() else {}
    workflow=(ROOT/'.github/workflows/tokyo_api_deploy.yml').read_text()
    account=re.search(r'EXPECTED_AWS_ACCOUNT: "(\d+)"',workflow).group(1)
    identity=aws('sts','get-caller-identity','--query','Account')
    assert identity==account, 'Unexpected account; stop'
    query='{MemorySize:MemorySize,Timeout:Timeout,Architectures:Architectures,EphemeralStorage:EphemeralStorage,PackageType:PackageType,State:State,LastModified:LastModified,Runtime:Runtime,Vpc:VpcConfig,EnvironmentKeys:keys(Environment.Variables),ReservedConcurrency:ReservedConcurrentExecutions}'
    config=aws('lambda','get-function-configuration','--function-name',FUNCTION,'--region',REGION,'--query',query)
    function_url=aws('lambda','get-function-url-config','--function-name',FUNCTION,'--region',REGION)
    concurrency=aws('lambda','get-function-concurrency','--function-name',FUNCTION,'--region',REGION)
    code=aws('lambda','get-function','--function-name',FUNCTION,'--region',REGION,'--query','Code.{ImageUri:ImageUri,ResolvedImageUri:ResolvedImageUri}')
    result=dict(checked_at=datetime.now(timezone.utc).isoformat(),account_verified=True,
        region=REGION,function=FUNCTION,config=config,function_url=function_url,concurrency=concurrency,code=code)
    (folder/'inventory.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    (folder/'read-only-commands.json').write_text(json.dumps(commands,indent=2),encoding='utf8')
    print('Read-only audit complete; no environment variable values requested.')


if __name__=='__main__':
    main()
