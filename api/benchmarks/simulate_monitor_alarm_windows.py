"""Exercise proposed alarm thresholds against synthetic 5-minute observations.

This models the configured windows locally. AWS missing-data evaluation and SNS
delivery must be checked in the isolated AWS acceptance test.
"""

import argparse
import json
from pathlib import Path

import yaml


def simulate(signal, config, *, missing_is_failure):
    width = int(config["EvaluationPeriods"])
    threshold = int(config["DatapointsToAlarm"])
    state, transitions = False, []
    for slot in range(width - 1, len(signal)):
        window = signal[slot - width + 1:slot + 1]
        samples = [missing_is_failure if point is None else point for point in window]
        if config["TreatMissingData"] == "ignore" and all(point is None for point in window):
            continue
        alarm = sum(samples) >= threshold
        if alarm != state:
            transitions.append({"minute": slot * int(config["Period"]) // 60, "state": "ALARM" if alarm else "OK"})
            state = alarm
    return transitions


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--template", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    template = yaml.load(args.template.read_text(encoding="utf-8-sig"), Loader=yaml.BaseLoader)
    resources = template["Resources"]
    failure = resources["ApiProbeFailure"]["Properties"]
    presence = resources["ApiProbeMissing"]["Properties"]
    transient = simulate([False, True, False, False, False], failure, missing_is_failure=False)
    sustained = simulate([False, False, True, True, False, False], failure, missing_is_failure=False)
    stopped = simulate([False, False, False, None, None, False, False], presence, missing_is_failure=True)
    assert transient == []
    assert sustained == [{"minute": 15, "state": "ALARM"}, {"minute": 25, "state": "OK"}]
    assert stopped == [{"minute": 20, "state": "ALARM"}, {"minute": 30, "state": "OK"}]
    args.output.write_text(json.dumps({
        "scope": "local threshold model", "single_network_failure": transient,
        "sustained_outage_and_recovery": sustained, "missing_probe_and_recovery": stopped,
    }, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
