"""Add reviewed facility entrances to an existing, SHA-pinned display artifact.

No PBF rebuild, transit graph, credentials, or live service required.
Run from repo root; output must be a new file.
"""
import argparse
import hashlib
import json
from pathlib import Path

from display_walk_geometry import load_network, write_network


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--network', type=Path, required=True)
    parser.add_argument('--network-sha256', required=True)
    parser.add_argument('--facilities', type=Path, required=True)
    parser.add_argument('--facilities-sha256', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists() or args.output.resolve() in {
            args.network.resolve(), args.facilities.resolve()}:
        parser.error('output must be a new file')
    raw = args.facilities.read_bytes()
    if hashlib.sha256(raw).hexdigest() != args.facilities_sha256:
        raise ValueError('reviewed facility manifest SHA-256 mismatch')
    manifest = json.loads(raw)
    network = load_network(args.network, args.network_sha256)
    if 'facilities' in network:
        raise ValueError('use the original v1 network, not a previously enriched artifact')
    print(write_network(network, args.output, facilities=manifest))


if __name__ == '__main__':
    main()
