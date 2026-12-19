"""Build the refresh deployment ZIP inside the Python 3.14 amd64 Lambda image."""

import argparse
import platform
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path


MODULES = (
    "gtfs_refresh", "gtfs_refresh_compiled", "gtfs_loader", "gtfs_state",
    "tokyo_static_compatibility", "tokyo_timetable_choices",
    "toei_engine", "toei_gtfs_topology", "route_engine", "reviewed_walk_time", "walking_access",
    "tokyo_route_signatures", "tokyo_route_geometry",
    "gtfs_observability", "production_health_probe",
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if (sys.version_info[:2], sys.platform, platform.machine()) != ((3, 14), "linux", "x86_64"):
        parser.error("Use the Linux x86_64 Python 3.14 Lambda image")
    with tempfile.TemporaryDirectory(prefix="gtfs-refresh-package-") as directory:
        dependencies = Path(directory)
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "--only-binary=:all:", "--no-compile",
             "-r", str(args.api / "requirements-gtfs-refresh.txt"), "-t", directory],
            check=True,
        )
        with zipfile.ZipFile(args.output, "w", zipfile.ZIP_DEFLATED) as archive:
            for name in MODULES:
                filename = f"{name}.py"
                archive.write(args.api / filename, filename)
            for path in sorted(dependencies.rglob("*")):
                if path.is_file() and "__pycache__" not in path.parts:
                    archive.write(path, path.relative_to(dependencies))


if __name__ == "__main__":
    main()
