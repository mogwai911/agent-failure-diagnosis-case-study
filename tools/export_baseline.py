"""Export the first-run archive's outcome fields; do not copy prompts or traces."""
import argparse
import csv
import json
import sys
from pathlib import Path


FIELDS = ("split", "job", "trial_id", "task_id", "verifier_reward", "exception_type")
SPLITS = {"terminal-bench-dev": "dev", "terminal-bench-test": "test"}


def export(archive, output):
    trials = []
    for split_dir, split in SPLITS.items():
        jobs = sorted((archive / split_dir).glob("*/result.json"))
        if not jobs:
            raise ValueError(f"No job summaries under {split_dir}")
        for number, summary_path in enumerate(jobs, 1):
            job = f"{split}-{number:02}"
            expected = json.loads(summary_path.read_text(encoding="utf-8"))["n_total_trials"]
            paths = sorted(summary_path.parent.glob("*/result.json"))
            if len(paths) != expected:
                raise ValueError(f"{job}: found {len(paths)} trial files, expected {expected}")
            for path in paths:
                trial = json.loads(path.read_text(encoding="utf-8"))
                reward_fields = (trial.get("verifier_result") or {}).get("rewards") or {}
                reward = reward_fields.get("reward")
                if reward not in (None, 0, 1):
                    raise ValueError(f"Unexpected non-binary reward in {job}")
                error = (trial.get("exception_info") or {}).get("exception_type", "")
                trials.append((split, job, trial["task_name"], reward, error))

    tasks = {name: f"task-{i:03}" for i, name in enumerate(sorted({row[2] for row in trials}), 1)}
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(FIELDS)
    for i, (split, job, name, reward, error) in enumerate(trials, 1):
        writer.writerow((split, job, f"trial-{i:03}", tasks[name],
                         "" if reward is None else int(reward), error))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="Directory containing terminal-bench-dev and terminal-bench-test")
    parser.add_argument("-o", "--output", type=Path, help="Write CSV here; otherwise use stdout")
    args = parser.parse_args()
    if args.output:
        with args.output.open("w", encoding="utf-8", newline="") as stream:
            export(args.archive, stream)
    else:
        export(args.archive, sys.stdout)
