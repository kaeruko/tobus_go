"""Package the standard-library Tokyo monitor for the Lambda Python runtime."""

import argparse
import zipfile
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    api = Path(__file__).resolve().parents[1] / "api"
    with zipfile.ZipFile(args.output, "w", zipfile.ZIP_DEFLATED) as archive:
        for name in ("production_monitor.py", "production_health_probe.py", "gtfs_observability.py"):
            archive.write(api / name, name)


if __name__ == "__main__":
    main()
