"""Validation only: one adjacent float at root endpoint_offsets_m[i], nowhere else.

No rounding, relative/absolute epsilon, normalization, retry or fallback.
Successful comparisons return an audit of every accepted non-exact value.
"""
import math


class JsonMismatch(ValueError):
    pass


def compare_geometry(expected, actual):
    differences = []

    def mismatch(path, reason):
        raise JsonMismatch(f'{path}: {reason}')

    def visit(want, got, path=()):
        if type(want) is not type(got):
            mismatch(path, 'JSON type mismatch')
        if type(want) is float and (not math.isfinite(want) or not math.isfinite(got)):
            mismatch(path, 'non-finite JSON number')
        if type(want) is dict:
            if want.keys() != got.keys():
                mismatch(path, 'JSON keys mismatch')
            for key in want:
                if type(key) is not str:
                    mismatch(path, 'non-string JSON key')
                visit(want[key], got[key], (*path, key))
        elif type(want) is list:
            if len(want) != len(got):
                mismatch(path, 'JSON array length mismatch')
            for index, (a, b) in enumerate(zip(want, got, strict=True)):
                visit(a, b, (*path, index))
        elif type(want) in (str, bool, int, float, type(None)):
            if want == got:
                return
            offset = len(path) == 2 and path[0] == 'endpoint_offsets_m' and type(path[1]) is int
            if offset and type(want) is float and got in (
                math.nextafter(want, -math.inf), math.nextafter(want, math.inf)
            ):
                differences.append(dict(path=f'$.endpoint_offsets_m[{path[1]}]',
                    expected=want, actual=got, ulp_difference=1,
                    signed_ulp_difference=1 if got > want else -1,
                    expected_hex=want.hex(), actual_hex=got.hex()))
            else:
                mismatch(path, 'JSON value mismatch (offset tolerance is at most one adjacent float)')
        else:
            mismatch(path, 'unsupported JSON type')

    if type(expected) is not dict or type(actual) is not dict:
        raise JsonMismatch('geometry response must be a JSON object')
    # Offsets must be a flat numeric array even when both invalid inputs agree.
    for body in (expected, actual):
        if 'endpoint_offsets_m' in body:
            offsets = body['endpoint_offsets_m']
            if type(offsets) is not list or any(type(v) not in (int, float) for v in offsets):
                raise JsonMismatch('endpoint_offsets_m must be a numeric array')
    visit(expected, actual)
    return differences


def main():
    import argparse
    import hashlib
    import json
    from pathlib import Path
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('expected','actual','output'):
        p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--count',type=int,required=True)
    a=p.parse_args()
    if a.output.exists():p.error('use a new output')
    expected=json.loads(a.expected.read_text(encoding='utf8'))['cases']
    actual=json.loads(a.actual.read_text(encoding='utf8'))['geometry_cases']
    if len(expected)!=a.count or len(actual)!=a.count:
        raise JsonMismatch('HTTP case count mismatch')
    differences=[];exact=0
    for index,(want,got) in enumerate(zip(expected,actual,strict=True)):
        if type(got['http']) is not int or got['http']!=200:
            raise JsonMismatch(f'case {index}: HTTP status mismatch')
        accepted=compare_geometry(want['response'],got['body'])
        exact+=not accepted
        differences.extend(dict(case_index=index,**d) for d in accepted)
    report=dict(passed=True,cases=a.count,exact_cases=exact,adjacent_float_cases=a.count-exact,
        accepted_differences=differences,inputs=[dict(path=str(path),
        sha256=hashlib.sha256(path.read_bytes()).hexdigest()) for path in (a.expected,a.actual)])
    with a.output.open('x',encoding='utf8') as f:json.dump(report,f,ensure_ascii=False,indent=2,allow_nan=False)
    print(json.dumps(report,ensure_ascii=False))


if __name__=='__main__':main()
