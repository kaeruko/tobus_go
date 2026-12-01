"""Expand the pinned local trial map using exact semicolon-delimited refs."""
import hashlib
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
FOLDER = ROOT / '.automation'
AUDIT = 'station-identity-audit-2026-12-01.json'
OLD = 'station-facility-identity-candidate-2026-12-01.json'
NEW = 'station-facility-identity-candidate-2026-12-01-multiref.json'
AUDIT_SHA = 'cef7ccac811a6a99c4633bbf93ec45cc9f04e8c26b8ce9cbfeb98586ed08d102'
OLD_SHA = '45daab9e8f77bed7e2ba1731dc47a00a003b98a146a387b4e9c1397882e17d14'
OPERATORS = {'Toei': '東京都交通局', 'TokyoMetro': '東京地下鉄'}
NAME_KEYS = ('name', 'name:ja', 'name:en')
CODE_KEYS = ('ref', 'railway:ref', 'ref:station', 'station:ref')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load(name, expected):
    raw = (FOLDER / name).read_bytes()
    require(hashlib.sha256(raw).hexdigest() == expected, f'SHA mismatch: {name}')
    return json.loads(raw)


def norm(value):
    return value.replace('-', '')


def main():
    a, old = load(AUDIT, AUDIT_SHA), load(OLD, OLD_SHA)
    require(old['source_audit_sha256'] == AUDIT_SHA and old['inputs'] == a['inputs'], 'source mismatch')
    require(old['production_mapping_approved'] is False and len(old['mapping']) == 206, 'invalid old mapping')
    require(len(a['stations']) == len(old['rows']) == 334, 'station count mismatch')
    original = {row['station_id']: row for row in old['rows']}
    rows = []
    mapping = {}
    for r in a['stations']:
        sid = r['station_id']
        op = OPERATORS[sid.split(':')[1].split('.')[0]]
        code = r['station_code']
        row = dict(original[sid])
        require(row['station_code'] == code and row['station_name'] == r['name'], f'station changed: {sid}')
        if not code:
            rows.append(row)
            continue
        names, codes, matches = set(), set(), []
        for fid, facility in a['facilities'].items():
            for n in facility['station_points']:
                tags = n.get('tags', {})
                operator = tags.get('operator', '')
                if op not in operator.split(';'):
                    continue
                nt = {k: tags[k] for k in NAME_KEYS if k in tags and tags[k] in (r['name'], r['name_en'])}
                ct = {k: tags[k] for k in CODE_KEYS if k in tags and norm(code) in [norm(x.strip()) for x in tags[k].split(';')]}
                if nt:
                    names.add(fid)
                if ct:
                    codes.add(fid)
                if nt and ct:
                    matches.append({'facility_id': fid, 'osm_node_id': n['node'],
                                    'osm_station_point': n['point'], 'matched_name_tags': nt,
                                    'matched_code_tags': ct, 'operator_tag': operator,
                                    'evidence_url': f"https://www.openstreetmap.org/node/{n['node']}"})
        matched = {m['facility_id'] for m in matches}
        if len(matched) == 1 and matched == codes:
            status = 'candidate_unique'
            mapping[sid] = next(iter(matched))
        elif matched:
            status = 'held_duplicate_code_or_identity'
        elif not names:
            status = 'held_no_operator_name_match'
        else:
            status = 'held_name_code_disagree'
        row.update(status=status, operator_name_candidates=sorted(names),
                   operator_code_candidates=sorted(codes), same_node_matches=matches)
        rows.append(row)
    require(all(mapping.get(sid) == fid for sid, fid in old['mapping'].items()), 'existing mapping changed')
    require(len(mapping) == 241, 'unexpected expanded mapping count')
    added = sorted(set(mapping) - set(old['mapping']))
    require(len(added) == 35, 'unexpected addition count')
    result = dict(old)
    result['policy'] = dict(old['policy'], code='exact station number after ASCII hyphen removal; split semicolon-delimited OSM code tags into individual trimmed tokens; preserve case')
    result['parent_candidate_sha256'] = OLD_SHA
    result['summary'] = {'counts': dict(Counter(r['status'] for r in rows)),
                         'unique_facilities_in_mapping': len(set(mapping.values())),
                         'operator_counts': dict(Counter(s.split(':')[1].split('.')[0] for s in mapping)),
                         'added_station_ids': added}
    result['mapping'] = mapping
    result['rows'] = rows
    raw = (json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + '\n').encode('utf-8')
    require(hashlib.sha256(raw).hexdigest() == 'be37026a56e4c187c437e54b20b8b5b52451f9646e3f301758f0699d76853752',
            'expanded candidate SHA mismatch')
    with (FOLDER / NEW).open('xb') as f:
        f.write(raw)
    print(json.dumps(result['summary'], ensure_ascii=False, indent=2))
    print('SHA256:', hashlib.sha256(raw).hexdigest())


if __name__ == '__main__':
    main()
