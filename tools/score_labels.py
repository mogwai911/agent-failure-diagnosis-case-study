"""Count diagnostic label agreement from the released offline CSV files."""

import argparse
import csv
import json
from collections import Counter
from pathlib import Path


DATA = Path(__file__).resolve().parents[1] / "data" / "diagnostics"
COMPARISONS = {"match", "mismatch", "no_primary", "not_recorded"}
L1 = {"success", "timeout", "infra", "verifier_fail"}
L2 = {
    "infra.daytona", "infra.network", "timeout.reasoning_failure",
    "timeout.slow_progress", "timeout.stuck_loop", "timeout.tool_hang",
    "verifier_fail.incomplete", "verifier_fail.incomplete_solution",
    "verifier_fail.knowledge_gap", "verifier_fail.logic_error",
    "verifier_fail.misunderstanding", "verifier_fail.test_pollution",
    "verifier_fail.wrong_output",
}


def read_rows(directory, filename):
    with (directory / filename).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def index_rows(rows, key):
    result = {row[key]: row for row in rows}
    if len(result) != len(rows):
        raise ValueError(f"Duplicate {key} in input")
    return result


def validate_labels(row, prefix):
    if row[prefix + "_l1"] not in L1:
        raise ValueError("Unrecognized L1 category")
    fields = [row[prefix + "_l2_primary"]]
    fields.extend(row.get(prefix + "_l2_secondary", "").split("|"))
    if any(value and value not in L2 for value in fields):
        raise ValueError("Unrecognized L2 category")


def comparisons(row):
    validate_labels(row, "human")
    validate_labels(row, "judge")
    strict = row["strict_comparison"]
    relaxed = row["relaxed_comparison"]
    if strict not in COMPARISONS or relaxed not in COMPARISONS:
        raise ValueError("Unrecognized comparison status")
    if row["detail"] != "l2":
        raise ValueError("Unrecognized detail level")
    if row["secondary_recorded"] not in ("yes", "no") or (
        row["secondary_recorded"] == "no" and row["judge_l2_secondary"]
    ):
        raise ValueError("Secondary label and availability flag disagree")
    human, judge = row["human_l2_primary"], row["judge_l2_primary"]
    if not human or not judge:
        derived = ("no_primary", "no_primary")
    elif human == judge:
        derived = ("match", "match")
    elif row["secondary_recorded"] == "no":
        derived = ("mismatch", "not_recorded")
    else:
        secondary = row["judge_l2_secondary"].split("|")
        derived = ("mismatch", "match" if human in secondary else "mismatch")
    if derived != (strict, relaxed):
        raise ValueError(f"Inconsistent comparison in {row['snapshot']} / {row['trial_id']}")
    return derived


def metric(counts):
    eligible = counts["match"] + counts["mismatch"]
    return {
        "matches": counts["match"], "eligible": eligible,
        "no_primary": counts["no_primary"], "not_recorded": counts["not_recorded"]
    }


def score_group(rows):
    l1_matches = sum(row["human_l1"] == row["judge_l1"] for row in rows)
    strict, relaxed = Counter(), Counter()
    for row in rows:
        first, second = comparisons(row)
        strict[first] += 1
        relaxed[second] += 1
    return {
        "visible_pairs": len(rows),
        "l1": {"matches": l1_matches, "eligible": len(rows)},
        "strict_l2": metric(strict), "relaxed_l2": metric(relaxed)
    }


def summarize(directory, selected):
    archive = index_rows(read_rows(directory, "human_labels.csv"), "trial_id")
    for row in archive.values():
        validate_labels(row, "human")
    pairs = read_rows(directory, "paired_labels.csv")
    reports = index_rows(read_rows(directory, "historical_counts.csv"), "snapshot")
    snapshots = ["standalone_pair", *reports]
    identifiers = set()
    for row in pairs:
        key = row["snapshot"], row["trial_id"]
        if row["trial_id"] not in archive or row["snapshot"] not in snapshots or key in identifiers:
            raise ValueError("Unknown or repeated trial/snapshot pair")
        identifiers.add(key)
    if selected and selected not in snapshots:
        raise ValueError("Unknown snapshot. Choose from " + ", ".join(snapshots))
    groups = {}
    for name in [selected] if selected else snapshots:
        rows = [row for row in pairs if row["snapshot"] == name]
        group = score_group(rows)
        if name in reports:
            reported = {key: int(value) if value else None for key, value in reports[name].items() if key != "snapshot"}
            if reported["listed_pairs"] != len(rows):
                raise ValueError(f"Detail-row count differs from source index in {name}")
            group["historical_report"] = reported
        groups[name] = group
    return {
        "human_archive": {
            "trials": len(archive),
            "l1": dict(sorted(Counter(row["human_l1"] for row in archive.values()).items())),
            "diagnostic_lists": dict(sorted(Counter(row["diagnostic_list"] for row in archive.values()).items())),
        },
        "snapshots": groups
    }


def ratio(m):
    return f"{m['matches']}/{m['eligible']}" if m["eligible"] else "n/a (0 eligible)"


def display(result):
    base = result["human_archive"]
    print(f"Human archive: {base['trials']} distinct trials; L1 counts {base['l1']}")
    print(f"Evaluation lists: {base['diagnostic_lists']}")
    for name, group in result["snapshots"].items():
        print(f"\n{name}: {group['visible_pairs']} documented pairs")
        print(f"  This subset only: L1 {ratio(group['l1'])}; "
              f"strict L2 {ratio(group['strict_l2'])}; relaxed L2 {ratio(group['relaxed_l2'])}")
        if group['relaxed_l2']['no_primary'] or group['relaxed_l2']['not_recorded']:
            print(f"  Relaxed denominator excludes {group['relaxed_l2']['no_primary']} without primary "
                  f"and {group['relaxed_l2']['not_recorded']} without secondary evidence.")
        report = group.get("historical_report")
        if report:
            if report["reported_matches"] is None:
                printed = f"strict {report['reported_strict']}, relaxed {report['reported_relaxed']}"
            else:
                printed = f"matches {report['reported_matches']} (historical convention)"
            print(f"  Full historical report, transcribed: {printed} of {report['compared']}.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=DATA, help="directory containing the three diagnostic CSVs")
    parser.add_argument("--snapshot", help="restrict agreement output to one source snapshot")
    parser.add_argument("--format", choices=["text", "json"], default="text")
    args = parser.parse_args()
    try:
        result = summarize(args.data_dir, args.snapshot)
    except (OSError, KeyError, ValueError) as error:
        parser.exit(2, f"Cannot score diagnostic data: {error}\n")
    if args.format == "json":
        print(json.dumps(result, indent=2))
    else:
        display(result)


if __name__ == "__main__":
    main()
