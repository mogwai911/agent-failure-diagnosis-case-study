"""Recompute the archived trial-level first-run summary from the public CSV."""
import argparse
import csv
from collections import Counter, defaultdict
from pathlib import Path


DEFAULT = Path(__file__).resolve().parents[1] / "data" / "baseline_trials.csv"
INFRASTRUCTURE = {"APIConnectionError", "DaytonaError", "RateLimitError"}


def summarize(rows):
    groups = defaultdict(Counter)
    seen = set()
    for row in rows:
        trial = row["trial_id"]
        if trial in seen:
            raise ValueError(f"Duplicate trial ID: {trial}")
        seen.add(trial)
        reward = row["verifier_reward"]
        if reward not in ("", "0", "1"):
            raise ValueError(f"Unexpected reward for {trial}: {reward!r}")
        counts = groups[row["split"]]
        counts["total"] += 1
        if row["exception_type"] in INFRASTRUCTURE:
            counts["excluded"] += 1
        else:
            counts["eligible"] += 1
            counts[{"1": "success", "0": "zero", "": "missing"}[reward]] += 1
    return groups


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_path", type=Path, default=DEFAULT, nargs="?")
    args = parser.parse_args()
    with args.csv_path.open(encoding="utf-8", newline="") as stream:
        groups = summarize(csv.DictReader(stream))
    print("split  total  excluded  eligible  reward=1  reward=0  missing  success/eligible")
    for split, c in sorted(groups.items()):
        rate = f"{c['success'] / c['eligible']:.1%}" if c["eligible"] else "n/a"
        print(f"{split:<6} {c['total']:5} {c['excluded']:9} {c['eligible']:9}"
              f" {c['success']:9} {c['zero']:9} {c['missing']:8} {rate:>16}")
