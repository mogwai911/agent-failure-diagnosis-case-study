# Making agent failures diagnosable and actionable

**English** · [简体中文](README.zh-CN.md)

> Turning scattered agent failures into actionable workflow improvements.

This case study documents my work with LangChain Deep Agents on Terminal-Bench 2.0. When agents repeatedly fail at complex terminal tasks, I look for recurring failure patterns, investigate their causes, and decide what to change in the next iteration of the prompts, tools, environment, or evaluation process.

**Interactive walkthrough** · [English](https://mogwai911.github.io/agent-failure-diagnosis-case-study/) · [简体中文](https://mogwai911.github.io/agent-failure-diagnosis-case-study/zh/). Both versions cover the full diagnostic process. For a local preview, open the [English page](index.html) or the [Chinese page](zh/index.html).

**Supporting documents** · [Case study (Chinese)](docs/case_study.md) · [Workflow notes](docs/workflow.md) · [Evaluation notes](docs/evaluation.md) · [Failure cases](docs/failure_cases.md)

## Research report and reproducible archive

Read the [English research report](research/report.md) or [download the typeset PDF](research/report.pdf). Gemini 4 Carbon authored the report from Kaiyuan Zhu’s experimental archive.

| To inspect | Start here |
| --- | --- |
| First-run outcomes | [163 pseudonymous trials](data/baseline_trials.csv), [field definitions and extraction procedure](docs/baseline-data.md) |
| Human and model diagnoses | [Human labels, surviving paired labels, and historical counts](data/diagnostics/), [data provenance and scoring conventions](docs/diagnostic-data.md) |
| Original implementation and decision rules | [Historical label validator, template, taxonomy, and rubric](historical/) |
| Post-run review code | [Offline review utility, taxonomy, and examples](diagnostics/) |

To recompute the baseline counts and inspect the available judge comparisons from a local copy, run:

~~~sh
python tools/summarize_baseline.py
python tools/score_labels.py --snapshot final_test --format json
~~~

## 30-second overview

A verifier's pass/fail result tells me whether an agent completed a task. Improving the workflow also requires understanding where the run went wrong.

I sample failed runs and review their traces to determine whether the cause lies in task interpretation, the execution environment, the output contract, the debugging strategy, or the evaluation criteria. The diagnosis guides the next workflow change.

## Problem

Several problems can produce the same failed result.

- The agent may misunderstand the task.
- Dependencies, permissions, rate limits, or environment settings may interrupt execution.
- The output path, format, or interface may fail the verifier's checks.
- The agent may get stuck repeating local fixes.
- The evaluation criteria may need clarification.

The question is how to turn these scattered failures into evidence that can guide the next improvement.

## Diagnostic workflow

```text
Agent Runs -> Verifier Result -> Failure Sampling -> Human Review -> Failure Diagnosis -> Optimization Decision
```

The walkthrough illustrates what happens at each step. The system executes tasks, captures feedback, and helps organize evidence. I review the traces, judge whether a failure reflects a recurring pattern, and decide what to change.

## From failure types to targeted changes

| Failure type | What it means | What to change |
|---|---|---|
| Contract mismatch | The artifact appears correct, but its path, format, or interface fails the verifier's checks. | Clarify the output contract and add a post-run check. |
| Environment failure | Dependencies, permissions, rate limits, or environment configuration prevent the task from completing. | Isolate environment failures and track them separately from agent errors. |
| Debug loop drift | The agent repeatedly makes local fixes while sticking with a failing strategy. | Set a stopping condition and revisit the overall strategy. |
| Task meaning error | The approach makes sense under an incorrect interpretation of the goal. | Improve task interpretation and surface implicit constraints. |

## Diagnostic agreement

These figures measure agreement between the diagnostic labels and human review. Strict agreement requires a match on the primary cause. Relaxed agreement includes matches on either the primary or secondary cause assigned by the diagnostic judge.

| Comparison | Strict | Relaxed |
|---|---:|---:|
| Development | 88% | 92% |
| Test | 70% | 75% |

Task pass-rate snapshots and supporting evidence are documented in the [evaluation notes](docs/evaluation.md) and [results table](assets/result_table.md).

## Repository structure

```text
.
├── index.html
├── zh/
│   └── index.html
├── README.md
├── README.zh-CN.md
├── docs/
│   ├── case_study.md
│   ├── workflow.md
│   ├── evaluation.md
│   └── failure_cases.md
├── assets/
│   ├── styles.css
│   ├── workflow.mmd
│   └── result_table.md
└── sanitized_examples/
    ├── example_task.md
    ├── example_agent_trace.md
    └── example_evaluation.md
```

## Supporting documents

- [Case study (Chinese)](docs/case_study.md) covers the problem, the division of work, the results, and lessons learned.
- [Workflow notes](docs/workflow.md) describe the execution loop and where human review comes in.
- [Evaluation notes](docs/evaluation.md) explain L1 and L2 labels, strict and relaxed agreement, and the dataset splits.
- [Failure cases](docs/failure_cases.md) show representative failure patterns and possible fixes using sanitized examples.
- [Sanitized agent trace](sanitized_examples/example_agent_trace.md) shows an example execution trace.
- [Results table](assets/result_table.md) summarizes the recorded snapshots and their sources.

## Publication notes

This sanitized case study uses public benchmark tasks. The public materials exclude personal information, local paths, credentials, environment configuration, backups, and raw local execution traces.

Before publishing or redistributing a copy, check it for private paths, secrets, and personal or contact information. If the site moves, update the canonical URLs, language links, and GitHub document links in both HTML pages. Confirm that the license or terms of use cover the intended distribution.
