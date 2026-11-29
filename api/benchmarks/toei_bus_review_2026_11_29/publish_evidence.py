"""Export only reviewed, small audit results; preserve all original evidence.

Run from repo root after review.py:
python -X utf8 api/benchmarks/toei_bus_review_2026_11_29/publish_evidence.py
No network, production data writes, or Git operations.
"""
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[3]
EVIDENCE = ROOT / '.automation/toei-bus-review-2026-11-29'
NAMES = (
    'input-verification.json', 'manifest-comparison.json',
    'matched-source-sameAs-diffs.json', 'production-summary.json',
    'production-pole-diff.json', 'production-pattern-diff.json',
    'production-topology-diff.json', 'unchanged-inputs.json',
    'gtfs-seven-stop-boarding-fields.json', 'web-evidence-index.json',
    'evidence-sha256.json',
)


def sanitize(value):
    if isinstance(value, dict):
        return {k: sanitize(v) for k, v in value.items()}
    if isinstance(value, list):
        return [sanitize(v) for v in value]
    if isinstance(value, str):
        return value.replace(str(ROOT), '.').replace(ROOT.as_posix(), '.').replace('\\', '/')
    return value


def main():
    target = EVIDENCE / 'published'
    target.mkdir(exist_ok=True)
    provenance = []
    for name in NAMES:
        original = (EVIDENCE / name).read_bytes()
        payload = json.dumps(sanitize(json.loads(original.decode('utf-8-sig'))), ensure_ascii=False, indent=2) + '\n'
        if re.search(r'AIza[0-9A-Za-z_-]{30,}|(?:AKIA|ASIA)[A-Z0-9]{16}|gh[pousr]_[A-Za-z0-9]{20,}|-----BEGIN .*PRIVATE KEY-----|[?&](?:consumerKey|access_token|token|key)=[^&\s]+', payload, re.I):
            raise ValueError('Potential credential in publication: ' + name)
        (target / name).write_text(payload, encoding='utf8', newline='\n')
        provenance.append(dict(path=name, original_sha256=hashlib.sha256(original).hexdigest(),
                               published_sha256=hashlib.sha256(payload.encode()).hexdigest(), bytes=len(payload.encode())))
    (target / 'publication-manifest.json').write_text(json.dumps(provenance, indent=2)+'\n', encoding='utf8')
    print('Published JSON files:', len(provenance), 'bytes:', sum(x['bytes'] for x in provenance))


if __name__ == '__main__':
    main()
