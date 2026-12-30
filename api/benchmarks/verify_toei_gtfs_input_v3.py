"""Offline v3 ZIP -> compiled -> independent source comparison.

Example from repository root:
    python api/benchmarks/verify_toei_gtfs_input_v3.py --zip INPUT.zip \
        --sha256 KNOWN_ZIP_SHA256 --output-dir .automation/gtfs-v3-check-2026-12-28/current

Never calls AWS or modifies a live manifest. Output directory must be new.
"""

import argparse
import csv
import io
import json
import pathlib
import sys
import time
import zipfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from gtfs_loader import GtfsRepository, TOEI_GTFS_SCHEMA_VERSION
from gtfs_state import (
    build_compiled_state_from_zip, load_compiled_state, sha256_file, _safe_zip_members,
)


def fail(message):
    raise RuntimeError(f"Independent ZIP comparison failed: {message}")


def records(archive, members, filename, optional=False, encoding="utf-8"):
    if filename not in members:
        if optional:
            return
        fail(f"missing {filename}")
    with archive.open(members[filename]) as binary:
        with io.TextIOWrapper(binary, encoding=encoding, newline="") as file:
            yield from csv.DictReader(file)


def source_minute(raw):
    hour, minute, second = map(int, raw.split(":"))
    return hour * 60 + minute + int(second >= 30)


def compare(zip_path, repo):
    # Check the decoded fields against the ZIP, not just against values saved
    # by the same parser. Verification uses low extra memory on large feeds.
    with zipfile.ZipFile(zip_path) as archive:
        members = _safe_zip_members(archive)
        count = 0
        for row in records(archive, members, "stops.txt"):
            stop = row["stop_id"]
            saved = repo.stops.get(stop)
            expected = (row["stop_name"], float(row["stop_lat"]), float(row["stop_lon"]),
                        int(row["location_type"]), row["parent_station"])
            if saved is None or tuple(saved[key] for key in (
                    "name", "lat", "lon", "location_type", "parent_station")) != expected:
                fail(f"stop_id={stop!r}")
            count += 1
        if count != len(repo.stops):
            fail("stop count")

        translations_id, translations_name = {}, {}
        for row in records(archive, members, "translations.txt", optional=True, encoding="utf-8-sig"):
            if (row["table_name"], row["field_name"], row["language"]) != ("stops", "stop_name", "en"):
                continue
            if row["record_id"]:
                translations_id[row["record_id"]] = row["translation"].strip()
            if row["field_value"]:
                translations_name[row["field_value"]] = row["translation"].strip()
        for stop, saved in repo.stops.items():
            a, b = translations_id.get(stop), translations_name.get(saved["name"])
            source = ("record_id+field_value" if a and b else "record_id" if a else
                      "field_value" if b else None)
            if (saved["name_en"], saved["name_en_source"]) != (a or b, source):
                fail(f"translation stop_id={stop!r}")

        for filename, key, mapping in (("routes.txt", "route_id", repo.routes),
                                       ("trips.txt", "trip_id", repo.trips)):
            count = 0
            for row in records(archive, members, filename):
                if mapping.get(row[key]) != row:
                    fail(f"{filename} {key}={row[key]!r}")
                count += 1
            if count != len(mapping):
                fail(f"{filename} count")

        count = 0
        for row in records(archive, members, "stop_times.txt"):
            trip, sequence = row["trip_id"], int(row["stop_sequence"])
            expected = (row["stop_id"], source_minute(row["arrival_time"]),
                        source_minute(row["departure_time"]))
            flags = tuple(int(row.get(key) or "0") for key in ("pickup_type", "drop_off_type"))
            if repo.stop_times.get(trip, {}).get(sequence) != expected:
                fail(f"stop_time trip={trip!r} sequence={sequence}")
            if repo.get_stop_time_boarding(trip, sequence) != flags:
                fail(f"boarding trip={trip!r} sequence={sequence}")
            count += 1
        if count != sum(map(len, repo.stop_times.values())):
            fail("stop_time count")

        calendar = {}
        for row in records(archive, members, "calendar.txt", optional=True, encoding="utf-8-sig"):
            calendar[row["service_id"]] = {
                "weekdays": tuple(row[key] == "1" for key in (
                    "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")),
                "start_date": row["start_date"], "end_date": row["end_date"],
            }
        if calendar != repo.service_calendar:
            fail("calendar")
        exceptions = {}
        for row in records(archive, members, "calendar_dates.txt", optional=True, encoding="utf-8-sig"):
            exceptions.setdefault(row["date"], {})[row["service_id"]] = int(row["exception_type"])
        if exceptions != repo.service_exceptions:
            fail("calendar_dates")
    return count


def incident_counts(repo):
    # These two IDs caused the 2026-12-28 ODPT-dependent publication failure.
    # Report exact day-filtered occurrences without assuming they exist in a
    # different feed or are available on every date.
    target_ids = ("2598-04", "2589-03")
    result = {}
    for stop in target_ids:
        days = {}
        for day in ("2026-12-28", "2026-12-29", "2026-12-30"):
            active = repo.get_active_service_ids(day)
            days[day] = {
                "route_191_occurrences": sum(
                    repo.trips[trip]["service_id"] in active
                    for _, _, trip in repo.timetable_index.get(("191", stop), ())
                ),
            }
        result[stop] = {"present": stop in repo.stops, "days": days}
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--zip", type=pathlib.Path, required=True)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--output-dir", type=pathlib.Path, required=True)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=False)
    output = args.output_dir / "gtfs_state-v3.pkl.gz"
    start = time.perf_counter()
    artifact = build_compiled_state_from_zip(
        str(args.zip), source_sha256=args.sha256, output_path=str(output),
        schema_version=TOEI_GTFS_SCHEMA_VERSION,
    )
    compiled_at = time.perf_counter()
    repo = GtfsRepository("toei_bus", schema_version=TOEI_GTFS_SCHEMA_VERSION)
    if sha256_file(str(output)) != artifact.sha256:
        fail("compiled artifact checksum")
    load_compiled_state(repo, str(output), expected_source_sha256=args.sha256,
                        expected_record_counts=artifact.record_counts)
    loaded_at = time.perf_counter()
    compared = compare(args.zip, repo)
    finished = time.perf_counter()
    report = {
        "status": "passed", "source_sha256": artifact.source_sha256,
        "compiled_sha256": artifact.sha256, "compiled_bytes": output.stat().st_size,
        "schema_version": artifact.schema_version, "record_counts": artifact.record_counts,
        "validation_version": repo.input_validation["validation_version"],
        "location_counts": repo.input_validation["location_counts"],
        "used_pole_count": repo.input_validation["used_pole_count"],
        "first_service_date": repo.input_validation["first_service_date"],
        "last_service_date": repo.input_validation["last_service_date"],
        "independently_compared_stop_times": compared,
        "incident": incident_counts(repo),
        "seconds": {"compile": compiled_at - start, "load": loaded_at - compiled_at,
                    "compare": finished - loaded_at},
    }
    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    (args.output_dir / "report.json").write_text(rendered + "\n", encoding="utf-8")
    print(rendered)


if __name__ == "__main__":
    main()
