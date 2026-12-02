# Diagnostic labels and agreement

The archive supports two different questions. The human labels describe **46 distinct trials**. Agreement is observable only where a human label and a judge label survive for the same trial and snapshot. The release contains **one pair joined from raw JSON files** and **29 pairs explicitly listed in five reports**, covering **22 distinct trials** across all six sources. Report detail concentrates on disagreements and relaxed-only matches. Its score describes that selected subset.

Run from the repository root with Python 3.8 or newer; no packages, login or network are required.

~~~sh
python tools/score_labels.py
python tools/score_labels.py --snapshot final_test --format json
~~~

## Released tables

| File under data/diagnostics | Row unit | Contents |
| --- | --- | --- |
| human_labels.csv | One archived human-labeled trial | Pseudonym, diagnostic-list membership, L1 outcome and available L2 cause labels. |
| paired_labels.csv | One trial in one comparison source | Human and judge L1, available L2 labels, availability of secondary evidence, strict and relaxed comparison status. The same trial can occur at different times. |
| historical_counts.csv | One archived report | Summary numbers as printed, including older “matches” counts, later strict/relaxed counts and number of pairs individually documented in the report. |

Human archive L1 counts are **20 timeout, 20 verifier_fail, 4 infra and 2 success**. The two diagnostic assignment lists partition the archive into 26 development-list IDs and 20 regression-list IDs. These list names describe judge development and regression work. All 46 join to the directory labeled development in the original first-run benchmark archive. The diagnostic report named test and the benchmark test-run collection have different meanings. Diagnostic IDs and baseline IDs have independent namespaces.

A public trial ID follows the ordinal in the archived 46-entry label index. It remains stable across snapshots. Assignment used exact original trial identifiers privately, including the run suffix. The release removes source identifiers, free text, task names, commands and trajectories. All 46 human rows and all 30 pairs preserve the recorded general-purpose L1/L2 categories. Only 13 distinct nonempty L2 categories appear in the source records. Historical category spellings such as `verifier_fail.incomplete` and `verifier_fail.incomplete_solution` remain distinct. Multiple secondary labels use a vertical bar. A blank judge secondary with `secondary_recorded=no` means the source omitted that field; with `yes` it means the source recorded an empty list.

## Reading a score

Strict L2 compares the two primary labels. Relaxed L2 also accepts the human primary among the judge's secondary labels. When an earlier report prints a differing primary and does not give a secondary field, the relaxed result is unknown. When a pair lacks a substantive L2 primary, the scorer excludes it from L2 denominators; it still contributes to L1. The scorer derives every comparison from public label strings and checks it against the saved comparison fields. A primary match also counts once as a relaxed match, including when the secondary field is unavailable. Each snapshot is scored separately.

| Final snapshot | Full report, as printed | Recoverable detail in the report | Score of that detail under the release rule |
| --- | --- | --- | --- |
| Development | 22/25 strict and 23/25 relaxed | Four pairs, one without a substantive primary | 0/3 strict and 2/3 relaxed |
| Test | 14/20 strict and 15/20 relaxed | Seven pairs, one without a substantive primary | 0/6 strict and 2/6 relaxed |

Both final reports list **two** relaxed-only matches. Their strict and relaxed summary totals differ by **one** in each report. Both also list a success with an empty human primary and a judge primary rendered as a missing-value marker. The retained material does not settle the bookkeeping discrepancy. The release keeps the original headline totals beside the observable detail. Neither row is a task-success measurement. The separate raw-file pair T026 has the same L1 on both sides (`verifier_fail`). Its human primary is `verifier_fail.misunderstanding`; the judge proposed `verifier_fail.knowledge_gap` and secondary `verifier_fail.incomplete_solution`. It is an L2 mismatch under both definitions.

The separate published 122-trial judge-label distribution records 41 success, 39 timeout, 31 verifier_fail and 11 infra. These are aggregate counts from another snapshot, not 122 paired human/judge trials.

## Source-file mapping

Paths below are relative to the original project. Restricted files are not bundled.

| Original file or collection | How it was used |
| --- | --- |
| backup/human_label_runs/*/human_label.json | One human record per trial; the trial identifier in the JSON was matched to its directory. Only category fields entered the public table. |
| all_runs_labels.txt | Numbered source index defining T001 through T046; its 46 L1, primary and secondary triples were compared with the per-trial human files and agreed. |
| judge_dev.txt and judge_regression.txt | Exact trial-ID join for the diagnostic list column. No overlap. These are lists, not judge predictions. |
| judge_label.json | Standalone judge output, joined to its matching human file in the backup collection as T026. It is not assigned to a dated comparison run. |
| human_label.json | Standalone human file for T015, a different trial, with an L2 revision relative to the archived copy. It did not replace the archived labels or supply the raw judge's partner. |
| judge_vs_human__2026-01-18__02-08-43.md | review_0208: four explicitly listed pairs; summary 22/26 under its original match convention. |
| judge_vs_human__2026-01-18__02-33-47.md | review_0233: seven explicitly listed pairs; summary 13/20 under its original match convention. |
| comparison_report.md | review_1332: seven explicitly listed pairs; summary 18/25 under its original match convention. |
| judge_dev_comparison_report.md | final_development: four explicit pairs and original summary. |
| judge_test_comparison_report.md | final_test: seven explicit pairs and original summary. |
| label_distribution_report.md | Source of the separately published 122-trial aggregate; excluded from the per-trial agreement denominator. |

Each report-derived pair uses the human and judge values printed together at the time. Historical human judgments can differ from the backup copy. Cases absent from a report's detailed lists have no assigned judge prediction in this release.

[Open the archived batch distribution](../data/diagnostics/batch-distribution.md).
