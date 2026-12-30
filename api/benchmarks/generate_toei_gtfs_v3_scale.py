"""Generate a synthetic, repeatable large input (not official transit data).

Usage: python api/benchmarks/generate_toei_gtfs_v3_scale.py OUTPUT.zip
"""
import argparse
import csv
import hashlib
import pathlib
import shutil
import tempfile
import zipfile


def create_zip(output):
    with tempfile.TemporaryDirectory(prefix="toei-v3-scale-") as folder:
        root = pathlib.Path(folder)

        def write(name, header, rows):
            with (root / name).open("w", encoding="utf-8", newline="") as file:
                writer = csv.writer(file)
                writer.writerow(header)
                writer.writerows(rows)

        stops = [f"{n//3+1:04d}-{n%3+1:02d}" for n in range(3692)]
        parents = [f"{n+1:04d}" for n in range(1673)]
        write("stops.txt", ["stop_id", "stop_name", "stop_lat", "stop_lon",
                            "location_type", "parent_station"],
              [(p, p, 35.6, 139.8, 1, "") for p in parents]
              + [(s, s, 35.6, 139.8, 0, s.split("-")[0]) for s in stops])
        write("translations.txt", ["table_name", "field_name", "language", "translation",
                                   "record_id", "field_value"],
              (("stops", "stop_name", "en", s, s, "") for s in stops))
        write("routes.txt", ["route_id", "route_short_name", "route_type"],
              ((f"{n:03d}", f"路線{n}", 3) for n in range(150)))
        write("calendar_dates.txt", ["service_id", "date", "exception_type"],
              [("special", "20261229", 1)])
        write("trips.txt", ["route_id", "service_id", "trip_id"],
              ((f"{i%150:03d}", "special", f"SYNTHETIC-{i:06d}") for i in range(63295)))

        def occurrences():
            for i in range(63295):
                for j in range(20 if i < 16230 else 19):
                    minute = 420 + i % 300 + 4 * j
                    clock = f"{minute//60:02d}:{minute%60:02d}:00"
                    yield f"SYNTHETIC-{i:06d}", clock, clock, stops[(23*(i%150)+j)%3692], j*2, 0, 0

        write("stop_times.txt", ["trip_id", "arrival_time", "departure_time", "stop_id",
                                 "stop_sequence", "pickup_type", "drop_off_type"], occurrences())
        with zipfile.ZipFile(output, "x", zipfile.ZIP_DEFLATED) as archive:
            for path in sorted(root.glob("*.txt")):
                # Fix original measurement timestamps and Unix file permissions.
                info = zipfile.ZipInfo(path.name, (2026, 12, 28, 22, 19,
                                                   32 if path.name == "stop_times.txt" else 28))
                info.compress_type = zipfile.ZIP_DEFLATED
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                info.file_size = path.stat().st_size
                with path.open("rb") as source, archive.open(info, "w") as dest:
                    shutil.copyfileobj(source, dest)
    with output.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=pathlib.Path)
    args = parser.parse_args()
    print(create_zip(args.output))
