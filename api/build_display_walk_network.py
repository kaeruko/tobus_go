"""Build a standalone display artifact, without loading/rebuilding transit data.

python api/build_display_walk_network.py --config <pinned-osm-config.json> --output <display.json.gz>
Uses the existing OSM compiler and config verifier (osmium is build-only).
"""
import argparse
from pathlib import Path

from display_walk_geometry import write_network
from tokyo_osm_build import compile_network, load_config


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    config = load_config(args.config)
    if args.output.exists() or args.output.resolve() == config['pbf']:
        parser.error('Output must be a new file, separate from the source')
    print(write_network(compile_network(config), args.output))


if __name__ == '__main__':
    main()
