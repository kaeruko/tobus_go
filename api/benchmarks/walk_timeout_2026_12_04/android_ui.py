"""Native Android UI test evidence when an embedded Windows view is stale.

Each call does at most one action, then captures actual device pixels and UI XML.
Actions must be chosen from the preceding observed device state. No permissions,
settings, user-data deletion, or external links are automated by this helper.
Usage: python -X utf8 .../android_ui.py --output NEW_DIR [--tap X Y|--text ASCII|--key CODE|--swipe X1 Y1 X2 Y2 MS]
"""
import argparse
import datetime
import json
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--device', default='emulator-5554')
    actions = p.add_mutually_exclusive_group()
    actions.add_argument('--tap', nargs=2, type=int)
    actions.add_argument('--text')
    actions.add_argument('--key', type=int)
    actions.add_argument('--swipe', nargs=5, type=int)
    a = p.parse_args()
    a.output.mkdir(parents=True, exist_ok=False)
    prefix = ['adb', '-s', a.device]
    action = None
    if a.tap:
        action = ['shell', 'input', 'tap', *map(str, a.tap)]
    if a.text is not None:
        assert a.text.isascii(), 'Use native ASCII typing; do not guess Unicode IME behavior'
        action = ['shell', 'input', 'text', a.text.replace(' ', '%s')]
    if a.key is not None:
        action = ['shell', 'input', 'keyevent', str(a.key)]
    if a.swipe:
        action = ['shell', 'input', 'swipe', *map(str, a.swipe)]
    if action:
        subprocess.run(prefix + action, check=True)
    (a.output/'action.json').write_text(json.dumps(dict(utc=datetime.datetime.now(
        datetime.timezone.utc).isoformat(), action=action), indent=2))
    with (a.output/'screen.png').open('xb') as f:
        subprocess.run(prefix + ['exec-out', 'screencap', '-p'], stdout=f, check=True)
    dump = subprocess.run(prefix + ['shell', 'uiautomator', 'dump', '/sdcard/walk-display-ui.xml'],
                   check=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    (a.output/'dump.log').write_bytes(dump.stdout)
    assert b'dumped to:' in dump.stdout, 'UI hierarchy unavailable; inspect saved screen, never reuse stale XML'
    subprocess.run(prefix + ['pull', '/sdcard/walk-display-ui.xml', str(a.output/'ui.xml')],
                   check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    root = ET.parse(a.output/'ui.xml')
    for n in root.iter('node'):
        at = n.attrib
        if at.get('text') or at.get('content-desc') or at.get('focused') == 'true':
            print(json.dumps({k:at.get(k) for k in ['text','content-desc','class','bounds','focused']}, ensure_ascii=False))


if __name__ == '__main__':
    main()
