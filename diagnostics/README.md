# Offline trial review

This directory packages the part of Kaiyuan Zhu's Terminal-Bench 2.0 evaluation work that reads completed runs and separates **the observed outcome** from **the proposed explanation**. Use it to inspect an existing local trial or work through the included example.

## Try the example

From this directory, with Python 3.8 or newer:

```console
python review_case.py examples/transit-table
```

The output reports `l1 = verifier_fail`, a reward of zero from `result.json`, and one passed and one failed recorded check. It lists possible explanations in the archived rubric's order. All candidates in that list are **review prompts**. It does not guess which one happened. Read the [two pieces of case evidence](examples/transit-table/case_notes.md), then compare your diagnosis with the [illustrative human label](examples/transit-table/reviewer_label.json).

## Use a completed trial

```console
python review_case.py path/to/trial
```

The script reads the following files under the supplied directory. It writes the review to standard output and leaves the records untouched.

| File | Information used |
| --- | --- |
| `verifier/reward.txt` | Primary source for the numeric verifier reward. |
| `result.json` | Recorded exception type and fallback reward in `verifier_result.rewards.reward`. |
| `verifier/ctrf.json` | Optional counts by status from `results.tests`. |
| `exception.txt` | For a recorded `RuntimeError`, checks three historical message signatures and emits a category name. The raw exception text is not printed. |

For a `RuntimeError`, the three historical signature families are image-fetch failure, command timeout and container startup failure. For example, a command-timeout *hint* on a `RuntimeError` remains distinct from the run-level `AgentTimeoutError` classification. Missing outcome evidence is returned as `unknown`. The [reviewer guide](TAXONOMY.md) includes the full set of primary cause labels, the evidence threshold, ambiguous boundaries and version differences in secondary labels.

## Prepare a classification prompt

```console
python review_case.py examples/transit-table --prompt examples/transit-table/review_evidence.json --public-id transit-01
```

This prints a complete offline review request. It includes the recorded outcome, historical label definitions and boundaries, three cited observations from the example, and instructions for returning the historical label fields. No model is invoked. A reviewer can read the request directly or use it as the input to a separate evaluation. The worked answer is excluded from the request.

Prompt exports use `review-case` as the trial name by default. Use `--public-id` to assign a distinct public alias to each case. The ordinary outcome command retains the original trial name or its directory-name fallback for local reconciliation. The alias applies to the outcome identifier; references and excerpts in the supplied evidence packet are reproduced as provided.

To review another case, supply a JSON array of objects with `source`, `ref` and `excerpt` strings. Select excerpts you have already cleared for sharing. The CLI treats those strings as text, without resolving file references or collecting additional logs. The portable prompt permits an empty primary label if the supplied evidence cannot support a cause. This preserves the distinction between an observed failure and an unsupported explanation.

## Try a historical case

```console
python review_case.py examples/scheduler-timeout --prompt examples/scheduler-timeout/review_evidence.json
```

The [scheduler case](examples/scheduler-timeout/README.md) includes redacted fields from an actual trial, its original reward, a packet of selected observations and the archived human verdict for comparison. The trial timed out, and its verifier recorded four of six checks as passed. The human and automated reviewers disagreed about why time ran out.

## Provenance

The archived inputs came from a January 2026 Terminal-Bench 2.0 / LangChain Deep Agents evaluation. The files here are a portable English reconstruction for reading the preserved records. The historical model-assisted judge and the benchmark runner are separate components. This utility analyzes existing files locally with the Python standard library.

| This edition | Historical source within the original project | What was carried over |
| --- | --- | --- |
| `review_case.py` outcome triage | `task-failure-analysis/SKILL.md`, “Fast Triage” and “L1 Classification” | Reward-first decision, fallback to the run record, timeout/other exception distinction. The stored protocol is implemented here as deterministic Python. |
| `review_case.py` runtime hints | `analyze_errors.py`, `analyze_runtime_errors` | The three literal checks and their precedence. The original sampled the first five job-level runtime errors and printed log tails. This edition inspects one already-selected trial and emits only the category. |
| `review_case.py --prompt` | `judge_agent_claude_sdk.py`, `load_skill_content` and `build_prompt`; `judge_agent.py`, `analyze_task` | The historical prompts combined the trial, rubric, instructions to locate decision evidence and a structured verdict. This edition embeds curator-selected excerpts and emits a self-contained prompt to standard output. The historical judge ran with a model and file tools; this edition does neither. |
| `TAXONOMY.md` | `task-failure-analysis/references/taxonomy.md`, `rubric.md` in that directory and the root `tie-break.md` | The historical labels, the order in which the judge reviewed candidates, and the distinction between outcome evidence and causal evidence. |
| Example label structure | `task-failure-analysis/references/label_template.json` | Field names and evidence references. The record and its observations are newly constructed for this example. |

The CLI reports aggregate test counts rather than reproducing a complete trace or a published performance measurement. It can be used to review the same class of evidence that informed the historical annotations.
