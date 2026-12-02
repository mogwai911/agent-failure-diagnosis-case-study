# First-run baseline data

[Download the trial table](../data/baseline_trials.csv). Each row represents a recorded trial, including retries. The same task can appear more than once. The table describes 163 trial result files from five January 8, 2026 jobs, covering 60 distinct development tasks and 29 distinct test tasks. Task identifiers preserve repetitions within this table. They have no mapping to the identifiers in the annotation tables.

## Recompute the published counts

From the repository root, run the following with Python 3. No API credentials, external packages or benchmark containers are required.

```sh
python tools/summarize_baseline.py
```

| Split | Total trials | Infrastructure exclusions | Eligible | Reward 1 | Reward 0 | Reward missing among eligible | Success / eligible |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Development | 128 | 11 | 117 | 41 | 72 | 4 | 35.0% |
| Test | 35 | 6 | 29 | 17 | 12 | 0 | 58.6% |

The historical summary classified three exception types as infrastructure exclusions: `APIConnectionError`, `DaytonaError`, and `RateLimitError`. An agent timeout stays in the denominator. Verifier reward and exception type are recorded separately: a timeout can coexist with reward 1, reward 0 or no recorded reward. Four eligible development trials ended in a timeout with no recorded reward. The historical development note grouped all 76 eligible non-successes under “Reward = 0”; the underlying files distinguish 72 explicit zeros from four missing rewards. The success fraction is the same under both descriptions.

## Column definitions

- `split` is the experimenter's development or test run grouping.
- `job` labels jobs in directory-name order within the split. Development jobs contain 120 and 8 trials. Test jobs contain 29, 3 and 3.
- `trial_id` is a release-specific row identifier. `task_id` is a release-specific task identifier shared across repeated attempts. The CSV omits task names. Because task codes follow alphabetical order and trials can repeat, someone with the original task list may be able to link those codes to names.
- `verifier_reward` comes from the trial's `verifier_result.rewards.reward`. A blank means the field was absent or had no value.
- `exception_type` is the recorded `exception_info.exception_type`. A blank means no exception was recorded.

## Source files and extraction

| Private source, relative to the TB2 archive | Public artifact | Transformation |
| --- | --- | --- |
| `backup/first run/terminal-bench-dev/<job>/<trial>/result.json` | Development rows in `data/baseline_trials.csv` | Read the task name to assign a within-release identifier; export only reward and exception class, split, job and identifiers. |
| `backup/first run/terminal-bench-test/<job>/<trial>/result.json` | Test rows in the same CSV | Same extraction. |
| `backup/first run/<split>/<job>/result.json` | Completeness check in `tools/export_baseline.py` | Compare the number of trial files with the job's declared `n_total_trials`. |
| `first run baseline/dev_run_analysis.md` and `test_run_analysis.md` | Historical comparison above | Cross-check the five archived jobs against the split totals. |

To regenerate the table from a separate copy of the original archive:

```sh
python tools/export_baseline.py "/path/to/tb2/backup/first run" --output baseline-regenerated.csv
python tools/summarize_baseline.py baseline-regenerated.csv
```

The exporter reads stored result files only. It does not run an agent. Trial prompts, verifier payloads, trajectories, and machine-specific configuration are not distributed in the CSV.
