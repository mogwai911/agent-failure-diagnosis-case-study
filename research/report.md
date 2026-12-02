# Beyond Binary Pass Rates: Failure Taxonomy Co-Evolution and Evidence-Gated Diagnostic Judging on Terminal-Bench 2.0

**Experimental Design, Execution & Annotation:** Kaiyuan Zhu (January 2026)  
**Retrospective Technical Report Authorship:** Authored and edited by Gemini from primary archived experimental records at the project owner's request (December 2026)  
**Companion Walkthrough & Repository:** [Interactive Case Study](https://mogwai911.github.io/agent-failure-diagnosis-case-study/) · [Repository Overview](../README.md)

---

## Abstract

Evaluations of autonomous command-line agents typically collapse multi-step execution traces into a binary pass/fail score (`reward ∈ {0, 1}`). While external verification is indispensable as the ground truth of task completion, binary pass rates conflate fundamentally distinct failure mechanisms—ranging from container and network outages to blocking shell commands, specification misinterpretations, destructive state mutations, and non-convergent parameter tuning. This technical report documents an empirical evaluation and failure-diagnosis study conducted with LangChain Deep Agents (`claude-sonnet-4-5-20250929`) on Terminal-Bench 2.0 (`89` distinct tasks partitioned into `60` development and `29` test tasks) orchestrated via Harbor and Daytona sandboxes.

To make failures diagnosable without corrupting task-level ground truth, the workflow enforces a strict architectural separation between **outcome verification** (handled deterministically by the benchmark test harness) and **root-cause attribution** (performed post hoc over execution artifacts). Across `46` manually annotated development-split trials (`20` `timeout`, `20` `verifier_fail`, `4` `infra`, `2` `success`), a two-level (`L1`/`L2`) failure taxonomy was iteratively refined over three open-coding rounds (`tax_v0` through `v0.3`), paired with structured disagreement adjudication and an evidence-gated tie-break rubric (`rubric_v1.2`). Comparing historical pre- and post-rubric LLM judge snapshots illustrates how explicit negative gates, ordered elimination cascades, and dual-source citation thresholds mitigated diagnostic category collapse (notably over-attribution to `verifier_fail.knowledge_gap` and catch-all `logic_error`). In preserved comparison reports, the calibrated judge recorded `22/25` (`88.0%`) strict primary-label agreement (`23/25`, `92.0%` relaxed) on the development snapshot and `14/20` (`70.0%`) strict (`15/20`, `75.0%` relaxed) on the 20-trial regression/test snapshot, though archival audit of the `30` surviving pair-level records (`22` distinct trials) also documents incomplete raw-array retention and an internal bookkeeping discrepancy in how those historical summaries counted relaxed-only and empty-primary `success` rows. Scaling the frozen judge across a `122`-trial development batch (`33.6%` `success`, `32.0%` `timeout`, `25.4%` `verifier_fail`, `9.0%` `infra`) identified `timeout.tool_hang` (`24.6%` of all trials) as the leading primary bottleneck while exposing `timeout.slow_progress` (`30.3%` combined prevalence) and `verifier_fail.logic_error` (`18.0%` combined prevalence) as pervasive compounding factors. We conclude by examining representative boundary cases, archival provenance limits, and concrete engineering controls mapped to the observed failure profile.

---

## 1. Introduction and Research Questions

Terminal-based software and systems benchmarks place language model agents inside stateful operating environments where task completion requires an extended chain of actions: inspecting unfamiliar file hierarchies, installing packages, invoking compilers or numerical solvers, interpreting `stdout`/`stderr` feedback, preserving intermediate state, and satisfying strict external output contracts. On suites such as Terminal-Bench 2.0, the benchmark harness evaluates the final container state via automated tests and emits a scalar reward (`reward = 1` for pass, `reward = 0` for fail, or an absent reward when interrupted by an unhandled execution exception).

Relying on aggregate pass rates alone creates an engineering blind spot. When two trials fail to achieve `reward = 1`, one run may have stalled indefinitely on an unattended package-manager lock (`dpkg`), another may have solved a mathematically coherent problem under a misread matrix-shape specification, and a third may have overwritten recoverable database evidence before creating a backup copy. Treating all three as undifferentiated "model failures" leads to unprincipled prompt trial-and-error and obscures whether a workflow modification resolves a targeted bottleneck or merely shifts failures into another category.

Conversely, delegating evaluation entirely to an unconstrained "LLM-as-a-Judge" introduces severe measurement hazards: unconstrained LLM judges frequently invent post-hoc rationalizations, conflate runner infrastructure faults with agent reasoning errors, or collapse diverse failure mechanisms into vague catch-all labels.

This report documents a retrospective technical study built around a **decoupled diagnostic architecture**: deterministic benchmark verifiers retain exclusive authority over *whether* a task succeeded, while a rubric-constrained diagnostic workflow classifies *why* unsuccessful runs failed. Grounded in the primary experimental records from January 2026 and audited against the accompanying offline data release, the study addresses three research questions:

- **RQ1 (Baseline Failure Heterogeneity and Repeat-Attempt Variance):** When a tool-using agent executes Terminal-Bench 2.0 tasks under containerized orchestration, how do outcomes distribute across infrastructure exclusions, execution timeouts, and verification failures, and how consistent are pass/fail outcomes across repeated attempts on the same task?
- **RQ2 (Taxonomy Co-Evolution and Tie-Break Governance):** How do iterative open coding, structured human–judge disagreement adjudication, and hierarchical tie-break rules mitigate diagnostic category collapse in automated root-cause classification?
- **RQ3 (Diagnostic Agreement, Archival Provenance, and Batch-Scale Bottlenecks):** What agreement levels were recorded across calibration and regression snapshots, what can and cannot be independently verified from surviving pair-level records, and what systemic bottlenecks emerge when profiling a `122`-trial development batch?

**Scope and Release Provenance Note:** The underlying experimental work was conducted in January 2026 as an engineering investigation into reproducible agent evaluation rather than an official leaderboard submission. In the accompanying public archive, byte-preserved historical specifications ([`../historical/`](../historical/README.md)), trial-level baseline outcomes ([`../data/baseline_trials.csv`](../data/baseline_trials.csv)), anonymized human and surviving paired diagnostic records ([`../data/diagnostics/`](../data/diagnostics/)), and a standard-library offline review adaptation ([`../diagnostics/review_case.py`](../diagnostics/review_case.py)) are distributed for direct inspection, while private model-invocation scripts, environment credentials, and raw execution trajectories are withheld for privacy and benchmark safety.

---

## 2. Experimental Architecture and Two-Axis Split Design

### 2.1 Execution Stack and Subject Agent Configuration

Benchmark trials were executed against **Terminal-Bench 2.0** (`terminal-bench@2.0`) through the **Harbor** evaluation runner (`harbor == 0.1.20`) backed by isolated **Daytona** / Docker container sandboxes. The evaluated subject agent used **LangChain Deep Agents** (`deepagents_harbor:DeepAgentsWrapper`) with shell execution and filesystem tools, traced in LangSmith.

Across baseline data collection (January 8, 2026), the subject agent configuration was held constant to establish a controlled reference profile:

- **Backbone Model:** `anthropic:claude-sonnet-4-5-20250929`
- **Sampling Temperature:** `temperature = 0`
- **Maximum Output Tokens:** `max_tokens = 20,000`
- **Per-Trial Execution Ceiling:** `1,800.0` seconds (30 minutes)
- **Orchestration Concurrency:** `4` concurrent workers (`-n 4`)

Each completed Harbor trial produced a structured directory of outcome and process files:

```text
<trial_directory>/
├── result.json               # Runner timestamps, fallback verifier reward, and exception_info
├── exception.txt             # Runner-level exception trace when a container/runtime error occurred
├── verifier/
│   ├── reward.txt            # Primary scalar ground-truth outcome (1 / >0 pass, 0 fail)
│   ├── ctrf.json             # Common Test Report Format JSON (test statuses and assertion traces)
│   ├── test-stdout.txt       # Verifier standard output
│   └── test-stderr.txt       # Verifier standard error (including OS/lock diagnostics)
└── agent/
    └── trajectory.json       # Step-by-step agent messages, tool calls, and observations (private)
```

### 2.2 Decoupling Outcome Verification from Failure Attribution

A core invariant of the architecture ([`../docs/evaluation.md`](../docs/evaluation.md), [`../docs/workflow.md`](../docs/workflow.md)) is that **diagnostic attribution never replaces or overrides the benchmark verifier**. Triage inspects the recorded verifier reward (`verifier/reward.txt`, falling back to `verifier_result.rewards.reward` in `result.json`) *before* inspecting `exception_info`.

The exported baseline table ([`../data/baseline_trials.csv`](../data/baseline_trials.csv); [`../docs/baseline-data.md`](../docs/baseline-data.md)) demonstrates why this precedence rule is empirically necessary: verifier rewards and runner exceptions are recorded independently, so `AgentTimeoutError` can coexist with `verifier_reward = 1`, `verifier_reward = 0`, or an absent reward. Specifically, in `baseline_trials.csv`, `2` eligible development trials (`D086`, `D087`) and `2` eligible test trials (`X005`, `X029`) recorded `AgentTimeoutError` at the 1,800-second boundary yet achieved `verifier_reward = 1` because valid target artifacts had already been written to disk before timeout and passed Harbor's post-execution test suite. Checking `exception_type` prior to `reward > 0` would misclassify genuine task completions as timeout failures.

### 2.3 Orthogonal Task and Diagnostic Split Design

Because Terminal-Bench 2.0 contains `89` tasks in this evaluation corpus, slicing tasks simultaneously across agent development/testing and diagnostic calibration/testing would fragment sample sizes. The experimental design separated **benchmark task splits** (which evaluate the subject agent) from **annotated trajectory lists** (which evaluate the diagnostic classifier):

```text
Axis A: Benchmark Tasks (89 distinct tasks — measures Subject Agent task completion)
├── Development task pool (60 tasks) ──► First-run baseline (2 jobs: 120 + 8 trials) & failure harvesting
│   └── Fast regression list (20 tasks) ► Reserved subset (10 stable pass + 10 diagnostic fail) for quick checks
└── Test task pool (29 tasks) ─────────► Milestone baseline snapshot (3 jobs: 29 + 3 + 3 trials)

Axis B: Human-Labeled Diagnostic Archive (46 trials, T001–T046, all joined to Axis A Development runs)
├── development diagnostic list (26 trial IDs) ──► Iterative calibration of taxonomy, rubric & judge prompts
└── regression diagnostic list (20 trial IDs) ───► Separate diagnostic list (reported in final_test snapshot)
```

| Dataset / List | Axis | Unit & Count | Public Release Representation | Role and Provenance Boundary |
| :--- | :--- | :--- | :--- | :--- |
| Development baseline | Agent Task | `60` tasks (`128` raw / `117` eligible trials) | Rows `D001`–`D128` in [`../data/baseline_trials.csv`](../data/baseline_trials.csv) | Baseline pass-rate & repeat-attempt variance; source pool for all `46` human labels |
| Test baseline | Agent Task | `29` tasks (`35` raw / `29` eligible trials) | Rows `X001`–`X035` in [`../data/baseline_trials.csv`](../data/baseline_trials.csv) | Disjoint task snapshot; zero overlap with human annotation or judge calibration |
| Human diagnostic archive | Judge Trace | `46` trials (`T001`–`T046`) | [`../data/diagnostics/human_labels.csv`](../data/diagnostics/human_labels.csv) | `20` `timeout`, `20` `verifier_fail`, `4` `infra`, `2` `success`; all `46` join to Development benchmark runs |
| Diagnostic `development` list | Judge Trace | `26` trials | `diagnostic_list = development` in `human_labels.csv` | Non-overlapping list of `26` annotated trials (`1` `success`, `2` `infra`, `12` `timeout`, `11` `verifier_fail`) |
| Diagnostic `regression` list | Judge Trace | `20` trials | `diagnostic_list = regression` in `human_labels.csv` | Non-overlapping list of `20` annotated trials (`1` `success`, `2` `infra`, `8` `timeout`, `9` `verifier_fail`) |

**Provenance Distinction:** As verified in [`../docs/diagnostic-data.md`](../docs/diagnostic-data.md), all `46` annotated trajectories join exclusively to the `development` directory of the first-run benchmark archive—confirming that the `29`-task benchmark test split was never used to design the taxonomy or calibrate the judge. Note that in the historical comparison reports, the diagnostic evaluation run named "test" (`final_test`, `N = 20`) refers to diagnostic trajectory evaluation rather than the `29`-task benchmark test split (`X001`–`X035`), and baseline IDs (`D*`/`X*`) and diagnostic IDs (`T001`–`T046`) use independent pseudonymous namespaces in the public release.

---

## 3. Methodology: Taxonomy Co-Evolution, Evidence-Gated Rubric, and Diagnostic Tooling

### 3.1 Three-Round Open Coding and Taxonomy Refinement (`tax_v0` → `v0.3`)

Rather than fixing an a priori error ontology, the classification scheme was developed iteratively through three documented rounds of open coding over failed development trajectories before freezing the byte-preserved specification in [`../historical/taxonomy.md`](../historical/taxonomy.md):

1. **Round 1 (`13` failed trials: `6` `timeout`, `7` `verifier_fail` — `v0` → `v0.1`):**
   - *Observed issues:* `timeout.slow_progress` absorbed `4/6` (`66.7%`) of timeouts while `timeout.stuck_loop` went unused (`0` cases), masking a `79`-step trial that repeatedly failed identical download attempts. Simultaneously, `verifier_fail.knowledge_gap` and `verifier_fail.logic_error` overlapped on build-packaging failures.
   - *Refinements:* Defined `timeout.stuck_loop` around repeated identical failure modes without strategy change, and introduced a counterfactual "expert test" (*Would a domain-knowledgeable practitioner using the same tools avoid this conceptual error?*) to separate missing domain/API knowledge (`knowledge_gap`) from flawed execution (`logic_error`).
2. **Round 2 (`20` failed trials: `10` `timeout`, `10` `verifier_fail` — `v0.1` → `v0.2`):**
   - *Observed issues:* `timeout.tool_hang` accounted for `5/10` (`50%`) of timeouts—chiefly unattended `apt-get install` stalls—leaving `timeout.install_or_build` at `0%` usage and conceptually redundant.
   - *Refinements:* Removed `timeout.install_or_build`, calibrated `major`/`minor` tag priorities to empirical frequencies, and restricted manual secondary labels to independent contributing causes (`18/20` human annotations carried empty `l2_secondary`).
3. **Round 3 (`19` `verifier_fail` trials — `v0.2` → `v0.3`):**
   - *Observed issues:* `verifier_fail.edge_case` had `0%` usage (`0/19`). Conversely, `verifier_fail.wrong_output` (`2/19`, `10.5%`—where the pipeline, file path, and format were valid, but the final selected line or decoded string was semantically wrong) proved distinct from implementation bugs (`logic_error`). Meanwhile, partial passes labeled `incomplete` (`2/19`) were frequently downstream consequences of `logic_error` or `knowledge_gap`.
   - *Refinements:* Removed `verifier_fail.edge_case`, promoted `verifier_fail.wrong_output` to `major`, demoted `verifier_fail.incomplete` to `minor`, and added a "careful re-read test" to `verifier_fail.misunderstanding`.

The finalized taxonomy ([`../historical/taxonomy.md`](../historical/taxonomy.md), [`../historical/validate_label.py`](../historical/validate_label.py)) defines **5 top-level `L1` outcomes** and **13 `L2` tags** (`12` substantive root-cause labels plus `unknown.insufficient_info`):

| `L1` Status | Deterministic Triage Criterion (`reward.txt` / `result.json`) | `L2` Tag | Operational Definition |
| :--- | :--- | :--- | :--- |
| `success` | `reward > 0` (verifier checks pass) | *(empty)* | Task objective and external verifier contract satisfied |
| `timeout` | `reward == 0` (or absent) and `exception_type == "AgentTimeoutError"` | `timeout.tool_hang` | Trajectory halts mid-tool with zero subsequent observations until timeout |
| `timeout` | Same as above | `timeout.stuck_loop` | `≥ 3` cycles of the same operation pattern hitting the same failure without strategy shift |
| `timeout` | Same as above | `timeout.slow_progress` | Continuous forward progress (new artifacts, improving metrics) cut short by time limit |
| `timeout` | Same as above | `timeout.reasoning_failure` | Necessary clues gathered, but agent fails to synthesize final logical step |
| `verifier_fail` | `reward == 0` and `exception_info == null` | `verifier_fail.test_pollution` | Functionally valid state mutated by the agent's own post-hoc verification commands |
| `verifier_fail` | Same as above | `verifier_fail.misunderstanding` | Pursued wrong objective, wrong target config/shape, or disallowed transformation |
| `verifier_fail` | Same as above | `verifier_fail.wrong_output` | Valid pipeline, path, and format, but factually or semantically wrong output value |
| `verifier_fail` | Same as above | `verifier_fail.incomplete` | Partial test pass with omitted steps not explained by logic or knowledge deficits |
| `verifier_fail` | Same as above | `verifier_fail.knowledge_gap` | Provable deficit regarding a domain API, format, or concept contract (strict gate) |
| `verifier_fail` | Same as above | `verifier_fail.logic_error` | Task and domain rules understood, but flawed execution sequence, overwrite, or bug (last resort) |
| `infra` | `reward == 0` (or absent) and non-timeout `exception_info` | `infra.network` | Upstream API HTTP `429` rate limits, TLS/proxy resets, or `APIConnectionError` |
| `infra` | Same as above | `infra.daytona` | Sandbox platform faults (`DaytonaError`, session creation `502 Bad Gateway`, disconnects) |
| `unknown` | Missing or corrupted outcome logs | `unknown.insufficient_info` | Insufficient retained log evidence to establish outcome or cause |

### 3.2 Disagreement Adjudication and the Evidence-Gated Rubric (`rubric_v1.2`)

Early judge runs showed that category definitions alone could not prevent an LLM judge from collapsing ambiguous failures into attractive default labels—either over-predicting `verifier_fail.knowledge_gap` on unfamiliar domain tasks or over-predicting `verifier_fail.logic_error` and `timeout.tool_hang`.

To establish auditable boundaries, human–judge disagreements were reviewed through structured **adjudication memos** using minimal evidence packets (`result.json`, failed assertions in `verifier/ctrf.json`, and targeted trajectory slices) and distilled into [`../historical/rubric.md`](../historical/rubric.md) (`rubric_v1.2`, which explicitly overrides `taxonomy.md` when tie-breaking). Importantly, adjudication audited **both** judge prompt defects and initial human label noise—documenting cases where raw trace evidence warranted updating an initial human label:

- **Destructive workflow order (`T010`, SQLite WAL recovery):** Initially coded by the human annotator as `knowledge_gap`, but trace tail evidence showed the agent queried the SQLite file before copying the Write-Ahead Log, triggered checkpointing that lost pending updates, and explicitly diagnosed its own sequencing mistake. Adjudicated as `verifier_fail.logic_error`.
- **Unobserved package-manager stall (`T035`, log regex processing):** Initially coded as `slow_progress`, but the trajectory ended immediately after an `apt-get install` invocation with output redirected and zero subsequent observations, corroborated by a `dpkg` lock message in `verifier/test-stderr.txt`. Adjudicated as `timeout.tool_hang`.
- **Syntactic edit-compile cycling (`T031`, Rust/C polyglot compilation):** Initially coded as `slow_progress`, but ~76 steps of comment-syntax tweaks repeatedly hit the same `g++` tokenization error on Rust syntax without introducing a new technique class. Adjudicated as `timeout.stuck_loop`.
- **Unrecognized library signature (`T042`, PyTorch pipeline parallelism):** Initially coded as `logic_error`, but verifier stack traces showed `TypeError` unpacking `NoneType` `position_embeddings` because decoder layers were called as `layer(hidden_states)` without required positional arguments. Adjudicated as `verifier_fail.knowledge_gap`.

From these adjudications, [`../historical/rubric.md`](../historical/rubric.md) codified four enforceable constraints:

1. **Minimum Dual-Source Evidence Gate (§0.1):** No `l2_primary` label may be assigned without citing at least two concrete evidence items (typically a failed test/assertion from `verifier/ctrf.json` plus an exception or decision step from `result.json` or `agent/trajectory.json`).
2. **Strict Elimination Ordering (§1):**
   - For `l1 = verifier_fail`, candidates must be checked in priority order: `test_pollution` → `misunderstanding` → `wrong_output` → `incomplete` → `knowledge_gap` *(strict gate)* → `logic_error` *(last resort after excluding all five above)*.
   - For `l1 = timeout`, candidates must be checked in order: `tool_hang` *(strict stall gate)* → `stuck_loop` → `slow_progress` → `reasoning_failure`.
3. **Hard Negatives and Confidence Caps (§2.5, §3.1, §4):** Misreading task specifications, seeds, dimensions, or allowed equivalence transformations is a **hard negative** for `knowledge_gap` (routing instead to `misunderstanding` or `wrong_output`). Selecting `knowledge_gap` as primary caps `confidence <= 0.7` unless a direct misconception excerpt is cited. Similarly, computationally heavy commands (`compile`, `train`, `download`) cannot be labeled `tool_hang` if new trajectory observations continue to appear. Borderline cases require populating `1–2` same-prefix `l2_secondary` tags and capping `confidence <= 0.7`.
4. **Narrative–Label Consistency Self-Check (§0.4):** After drafting `cause` and `evidence`, if the prose describes a specification misread while the label says `logic_error` or `knowledge_gap`—or describes an unreturned command while the label says `slow_progress`—the judge must *"fix the label, not the narrative."*

### 3.3 Historical Model-Assisted Judging vs. Released Offline Tooling

In the January 2026 study, batch diagnosis was executed via modular skill-guided Python runners (an initial LangChain Deep Agents runner with progressive skill middleware and a lower-overhead Claude Agent SDK batch runner, both using Claude Sonnet with keyword-first `jq`/`grep`/`rg` triage so multi-megabyte trajectories were not read line-by-line). Every generated JSON record was checked against [`../historical/label_template.json`](../historical/label_template.json) and [`../historical/validate_label.py`](../historical/validate_label.py) (note that while the rubric and template specify `1–2` secondary tags for all failed runs, `validate_label.py` enforces `L1`-prefix matching without rejecting empty secondary lists).

Because the historical runners coupled directly to live model APIs and private local trial directories, the public archive separates **byte-preserved historical specifications** ([`../historical/`](../historical/README.md)) from a **retrospective standard-library offline utility** ([`../diagnostics/review_case.py`](../diagnostics/review_case.py); [`../diagnostics/README.md`](../diagnostics/README.md)). `review_case.py` deterministically executes the `SKILL.md` outcome triage (`verifier/reward.txt` → `result.json` → `verifier/ctrf.json`, plus three historical `RuntimeError` signature hints from `exception.txt`) and can emit a self-contained classification prompt from curated evidence packets (such as the redacted real case [`../diagnostics/examples/scheduler-timeout/`](../diagnostics/examples/scheduler-timeout/README.md) and illustrative example [`../diagnostics/examples/transit-table/`](../diagnostics/examples/transit-table/case_notes.md)) without invoking a model or exposing raw logs.

---

## 4. Empirical Results

### 4.1 First-Run Baseline Outcomes and Repeat-Attempt Consistency (RQ1)

Table 1 reports the trial-level baseline outcomes recomputed directly from the `163` exported `result.json` records across five January 8, 2026 Harbor jobs ([`../data/baseline_trials.csv`](../data/baseline_trials.csv), verified via `python tools/summarize_baseline.py`; [`../docs/baseline-data.md`](../docs/baseline-data.md)). Three runner/platform exception classes—`APIConnectionError` (`4` dev), `DaytonaError` (`4` dev), and HTTP `429` `RateLimitError` (`3` dev, `6` test)—are isolated as infrastructure exclusions (`8.6%` of raw development trials; `17.1%` of raw test trials).

**Table 1: Recomputed First-Run Baseline Outcomes (`163` Trials in [`../data/baseline_trials.csv`](../data/baseline_trials.csv))**

| Split | Distinct Tasks | Jobs (Trials) | Total Trials | Infra Excluded | Eligible Trials | `reward = 1` (Pass) | `reward = 0` (Explicit) | Reward Missing (Timeout) | Pass Rate (`reward = 1` / Eligible) |
| :--- | ---: | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Development** | `60` | `2` (`120 + 8`) | `128` | `11` (`8.6%`) | `117` | `41` | `72` | `4` | **`35.0%`** (`41/117`) |
| **Test** | `29` | `3` (`29 + 3 + 3`) | `35` | `6` (`17.1%`) | `29` | `17` | `12` | `0` | **`58.6%`** (`17/29`) |

*(Note: Development and Test represent separate baseline snapshots over disjoint task sets with different attempt counts and difficulty distributions; they are not merged into a composite benchmark score.)*

Cross-tabulating the non-success outcomes in `baseline_trials.csv` by recorded `exception_type` and comparing repeated attempts on the development split yields three key findings for **RQ1**:

1. **Exact CSV exception decomposition vs. historical memo counts:**
   - On the **Test** split, the `12` eligible non-successes divide into `7` trials with `AgentTimeoutError` and `5` trials with no recorded exception (`verifier_fail`), matching the historical test note identically.
   - On the **Development** split, the `76` eligible non-successes (`72` explicit `reward = 0` plus `4` missing-reward timeouts) comprise **`42` trials with `AgentTimeoutError` (`55.3%`)** and **`34` trials with no recorded exception (`44.7%`)** in `baseline_trials.csv` (in addition to `2` `reward = 1` trials that also logged `AgentTimeoutError`). An earlier January 9 internal summary memo (`dev_run_analysis.md`, reflected in [`../assets/result_table.md`](../assets/result_table.md)) grouped those `76` development non-successes as `47` timeouts and `29` non-exception failures under a different snapshot or classification pass; readers recomputing from the released CSV will observe the exact `42` / `34` split. Under both decompositions, timeouts constitute the majority (`55%–62%`) of non-infrastructure failures.
2. **Repeat-attempt consistency across `57` paired development tasks:** In `baseline_trials.csv`, `57` of the `60` development tasks have at least two eligible trials (`3` tasks had `3` trials due to supplementary runs after infrastructure errors). Across those `57` paired tasks:
   - **`18` tasks (`31.6%`)** passed on both attempts (`Pass / Pass`);
   - **`5` tasks (`8.8%`)** produced mixed pass/fail outcomes across attempts (`Pass / Fail`, accounting for `18 × 2 + 5 = 41` total passes);
   - **`34` tasks (`59.6%`)** failed on both attempts (`Fail / Fail`; in the historical paired-run memo, those `34` double-failures comprised `17` double-timeouts, `12` double-verification failures, and `5` tasks that shifted between timeout and verification failure across attempts).
3. **Implication for ablation sensitivity:** Because `5` of `57` tasks (`8.8%`) flipped between pass and fail across identical-configuration runs (`temperature = 0`), single-pass deltas of `±4` percentage points fall within run-to-run execution variance caused by container scheduling, external network timing, and environment nondeterminism.

---

### 4.2 Diagnostic Agreement Across Snapshots and Archival Verification Boundaries (RQ2 & RQ3)

To evaluate how closely automated root-cause labels matched human annotations, we examine both the **transcribed summary counts** across five dated January 18–19 comparison reports ([`../data/diagnostics/historical_counts.csv`](../data/diagnostics/historical_counts.csv)) and the **surviving pair-level records** ([`../data/diagnostics/paired_labels.csv`](../data/diagnostics/paired_labels.csv), audited via `python tools/score_labels.py`; [`../docs/diagnostic-data.md`](../docs/diagnostic-data.md)).

**Table 2: Historical Comparison Report Summaries vs. Recoverable Pair-Level Detail**

| Snapshot ID (`historical_counts.csv`) | Historical Source Timestamp | Evaluated Trials (`N`) | Transcribed Historical Summary (`Strict` / `Relaxed`) | Pairs Listed in Report (`paired_labels.csv`) | `L1` Match on Listed Pairs | Qualitative Pattern Documented in Listed Disagreements |
| :--- | :--- | ---: | :--- | ---: | ---: | :--- |
| `review_0208` | `2026-01-18 02:08` | `26` | `22/26` (`84.6%` match) | `4` mismatches | `4/4` | Early dev list check: `3` of `4` listed mismatches within `timeout.*` (`T015`, `T023`, `T043`) |
| `review_0233` | `2026-01-18 02:33` | `20` | `13/20` (`65.0%` match) | `7` mismatches | `7/7` | **Pre-rubric collapse:** `5` of `7` listed errors over-predicted `knowledge_gap`; missed `test_pollution` (`T017`) |
| `review_1332` | `2026-01-18 13:32` | `25` | `18/25` (`72.0%` match) | `7` mismatches | `7/7` | **Opposite collapse:** visible `verifier_fail` errors shifted to `logic_error` (`T022`, `T033`); `timeout` to `tool_hang` (`T030`, `T031`) |
| **`final_development`** | `2026-01-18 22:46` | **`25`** | **`22/25` (`88.0%`) / `23/25` (`92.0%`)** | `4` (`2` relaxed-only, `2` mismatch) | `4/4` | `T010`, `T030` matched via secondary; `T022` (`knowledge_gap` vs. `logic_error`); `T040` (`success` empty-primary) |
| **`final_test`** | `2026-01-19 02:28` | **`20`** | **`14/20` (`70.0%`) / `15/20` (`75.0%`)** | `7` (`2` relaxed-only, `5` mismatch) | `7/7` | `T011`, `T014` matched via secondary; `4` substantive `L2` mismatches (`T002`, `T006`, `T021`, `T029`); `T008` (`success` empty-primary) |

*(In addition to the `29` report-derived rows above, `paired_labels.csv` includes `1` undated standalone raw-JSON pair, `T026`, which matched on `L1 = verifier_fail` and mismatched on `L2`, yielding `30` total pair records across `22` distinct trials.)*

Analyzing Table 2 alongside `score_labels.py` yields three essential conclusions—combining methodological insight (**RQ2**) with strict archival transparency (**RQ3**):

1. **Curbing category collapse via ordered tie-break gates (RQ2):** Across the documented conflict lists, unconstrained judging in `review_0233` (`13/20`, `65.0%`) over-assigned `verifier_fail.knowledge_gap` across diverse failure mechanisms (including `T007` `misunderstanding` and `T028` `wrong_output`) and missed `verifier_fail.test_pollution` (`T017`). Conversely, tightening `knowledge_gap` without an ordered decision cascade in `review_1332` (`18/25`, `72.0%`) caused errors to swing into default `logic_error` and `tool_hang` buckets. Enforcing the `rubric_v1.2` elimination order and negative gates eliminated the `T007`, `T017`, `T028`, and `T046` mismatches in `final_test` and stabilized `final_development` at `22/25` (`88.0%`) strict and `23/25` (`92.0%`) relaxed.
2. **What can and cannot be reconstructed from surviving files:** Because the full `25`-trial and `20`-trial judge JSON directories from the dated batch runs were not retained in the recovered archive—and the historical Markdown reports itemized only disagreements and `Relaxed-Only` matches—the `22`strict/`14`strict non-listed matching predictions cannot be inspected individually in `paired_labels.csv`. Consequently, exact set-membership identity between the `26`/`20` diagnostic lists (`human_labels.csv`) and the `25`/`20` final comparison runs—as well as strict prospective blindness of the `20`-trial evaluation split—cannot be independently proven from the surviving archive.
3. **Internal bookkeeping discrepancy in the two final comparison reports:** Close inspection of `final_development` and `final_test` ([`../docs/diagnostic-data.md`](../docs/diagnostic-data.md)) reveals two coexisting scoring artifacts in the historical comparison script:
   - First, both reports included a `success` trial (`T040` in `final_development`; `T008` in `final_test`) where human and judge agreed on `L1 = success` with no substantive failure cause, but empty string `""` versus `<none>` serialization caused the script to tally an `L2` mismatch (`no_primary` under `score_labels.py`, which excludes such rows from `L2` denominators).
   - Second, **both final reports explicitly enumerated two `Relaxed-Only` matches** (`T010` and `T030` in `final_development`; `T011` and `T014` in `final_test`), yet their printed summary numerators increased by **only one** between strict and relaxed agreement (`22 → 23` of `25`; `14 → 15` of `20`).
   - Under `score_labels.py`'s release scoring rule on the recoverable detail subset alone, `final_development` scores `0/3` strict and `2/3` relaxed (`1` `no_primary` excluded), and `final_test` scores `0/6` strict and `2/6` relaxed (`1` `no_primary` excluded). Because the unitemized predictions were not archived, the printed summary totals (`88.0%/92.0%` and `70.0%/75.0%`) cannot be algebraically explained by null-string normalization alone and are therefore preserved verbatim as historical reported counts alongside the verifiable subset records.

---

### 4.3 Batch-Scale Diagnostic Distribution Across 122 Trials (RQ3)

Once the taxonomy and rubric were frozen, the automated judge was run across a `122`-trial development batch on January 19–20, 2026 ([`../data/diagnostics/batch-distribution.md`](../data/diagnostics/batch-distribution.md), Run `2026-01-19__10-44-16`). Unlike the `46`-trial human archive, this `122`-trial table is an unannotated model-diagnostic profile over development runs (`0` `unknown` outputs).

**Table 3: Batch-Scale `L1` and `L2` Diagnostic Distribution (`N = 122` Trials, [`../data/diagnostics/batch-distribution.md`](../data/diagnostics/batch-distribution.md))**

| `L1` Category (`Count`, `% of 122`) | `L2` Tag | Primary Count | `% of All Trials (122)` | `% of Non-Success (81)` | Secondary Count | Combined (`Primary + Secondary`) | Combined `% of 122` |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **`success`** (`41`, `33.6%`) | *(none)* | `41` | `33.6%` | — | `0` | `41` | `33.6%` |
| **`timeout`** (`39`, `32.0%`) | `timeout.tool_hang` | `30` | `24.6%` | `37.0%` | `1` | `31` | `25.4%` |
| | `timeout.slow_progress` | `5` | `4.1%` | `6.2%` | `32` | **`37`** | **`30.3%`** |
| | `timeout.stuck_loop` | `4` | `3.3%` | `4.9%` | `1` | `5` | `4.1%` |
| | `timeout.reasoning_failure` | `0` | `0.0%` | `0.0%` | `6` | `6` | `4.9%` |
| **`verifier_fail`** (`31`, `25.4%`) | `verifier_fail.knowledge_gap` | `8` | `6.6%` | `9.9%` | `4` | `12` | `9.8%` |
| | `verifier_fail.misunderstanding` | `7` | `5.7%` | `8.6%` | `1` | `8` | `6.6%` |
| | `verifier_fail.logic_error` | `7` | `5.7%` | `8.6%` | `15` | **`22`** | **`18.0%`** |
| | `verifier_fail.wrong_output` | `6` | `4.9%` | `7.4%` | `7` | `13` | `10.7%` |
| | `verifier_fail.incomplete` | `2` | `1.6%` | `2.5%` | `6` | `8` | `6.6%` |
| | `verifier_fail.test_pollution` | `1` | `0.8%` | `1.2%` | `0` | `1` | `0.8%` |
| **`infra`** (`11`, `9.0%`) | `infra.network` | `7` | `5.7%` | `8.6%` | `5` | `12` | `9.8%` |
| | `infra.daytona` | `4` | `3.3%` | `4.9%` | `3` | `7` | `5.7%` |
| **Total** | | **`122`** | **`100.0%`** | **`100.0%` (`81`)** | — | — | — |

*(Denominator note: In the original January 20 report summary, `11` `infra` trials represent `9.0%` of all `122` batch trials and `13.6%` of the `81` non-success trials.)*

**Confidence Distribution:** Reported confidence across the `122` trials averaged `0.886` (range `0.650–1.000`), with `46` trials at `1.000` (`37.7%`), `44` trials in `[0.8, 1.0)` (`36.1%`), and `32` trials in `[0.6, 0.8)` (`26.2%`, or `39.5%` of the `81` non-successes) flagging multi-factor or borderline cases.

Three system-level findings stand out:
1. **Command/tool hangs dominate primary failures:** `timeout.tool_hang` (`30` primary cases; `37.0%` of all non-successes and `76.9%` of timeouts) is by far the largest single bottleneck, showing that unguarded blocking shell calls degrade benchmark completion more severely than high-level reasoning errors.
2. **Secondary labels surface compounding trajectory drag:** Because `rubric_v1.2` mandated `1–2` secondary tags on failed runs while restricting `logic_error` to last-resort primary status, `timeout.slow_progress` (`5` primary → `37` combined) and `verifier_fail.logic_error` (`7` primary → `22` combined) emerged prominently in secondary positions—capturing trajectories where inefficient exploration preceded a final hang or compounded a specification error.
3. **Non-degenerate spread across `verifier_fail.*`:** The `31` verification failures distributed across all six `verifier_fail` subcategories (`8` `knowledge_gap`, `7` `misunderstanding`, `7` `logic_error`, `6` `wrong_output`, `2` `incomplete`, `1` `test_pollution`), confirming that the rubric prevented single-bucket collapse during batch execution.

---

## 5. Qualitative Case Analyses of Diagnostic Boundaries

Four sanitized cases from [`../docs/failure_cases.md`](../docs/failure_cases.md) and [`../diagnostics/examples/scheduler-timeout/README.md`](../diagnostics/examples/scheduler-timeout/README.md) illustrate how observable artifacts separate superficially similar failures and motivate distinct workflow interventions.

### Case 1: Convergent Slow Progress vs. Non-Convergent Parameter Tuning (`llm-inference-batching-scheduler__yzq8aDk` / `T023`)
- **Inspectable Release Bundle:** [`../diagnostics/examples/scheduler-timeout/`](../diagnostics/examples/scheduler-timeout/README.md) (replayable offline via `python review_case.py examples/scheduler-timeout --prompt examples/scheduler-timeout/review_evidence.json`).
- **Observed Outcome & Verifier Signal:** Tasked with partitioning two `800`-request LLM inference buckets across at most `8` aligned tensor shapes under `8` strict cost, padding, P95 latency, and sequential-timecost inequalities, the run terminated with `AgentTimeoutError` at `1,800.0` seconds (`reward = 0`). Post-timeout verification (`verifier/ctrf.json`) passed `4` of `6` checks but failed `test_solution_shape_feasibility_and_batch_consistency` (selected shapes lacked coverage for a maximum aligned prompt length) and `test_performance_thresholds` (`bucket1 cost 313699957336.0 > 3.0e11`, `4.6%` above the ceiling).
- **Competing Diagnoses & Control Lesson:** Across `89` trajectory steps (`> 4.0M` cumulative prompt tokens), an archived reviewer note documented more than `20` scheduler revisions that lowered Bucket 1 cost from `~3.26 × 10^11` to `3.14 × 10^11`, leading the human annotation (`historical_human_decision.json`) to assign `timeout.slow_progress` (`confidence = 0.9`). By contrast, the automated judge (`review_0208` / `review_1332`) assigned `timeout.stuck_loop` (and `reasoning_failure` secondary in detailed analysis), emphasizing ~50 threshold-tweaking cycles that repeatedly hit the same multi-constraint barrier without switching from heuristic bucketing to an exact solver or fixing shape coverage. Rather than treating this disagreement as label noise, it identifies a concrete control requirement: **enforce a diminishing-returns circuit breaker that triggers formal feasibility analysis or strategy replacement after `K` consecutive sub-threshold parameter tweaks.**

### Case 2: Destructive Execution Sequencing on Stateful Inputs (SQLite WAL Recovery / `T010`)
- **Observed Mechanism ([`../docs/failure_cases.md`](../docs/failure_cases.md) Case 2):** Tasked with recovering all records from a SQLite database paired with an active Write-Ahead Log (WAL), the agent opened the live database before copying the directory. Opening the database triggered WAL checkpoint behavior, erasing unrecovered WAL state; `5` of `7` verifier checks passed, but expected WAL-updated record assertions failed.
- **Diagnostic Boundary & Control Lesson:** Adjudication separated permanent conceptual ignorance (`knowledge_gap`) from an avoidable state-mutating sequence mistake (`verifier_fail.logic_error`, matched via secondary in `final_development`). The corresponding workflow guardrail is general: **mandate copy-before-open snapshotting whenever inputs involve databases, journals, archives, or mutable binary state.**

### Case 3: Allowed-Equivalence Misread vs. Library Contract Deficit (`T026` and `T042`)
- **Observed Contrast:** In matrix recovery under a row-permutation-and-scaling equivalence contract ([`../docs/failure_cases.md`](../docs/failure_cases.md) Case 4; standalone raw pair `T026` in `paired_labels.csv`), the agent extracted a `10 × 10` SVD basis from an example configuration rather than recovering all `30` rows of the target `30 × 10` matrix. An early judge (`judge_v0.1`) labeled this `verifier_fail.knowledge_gap` (`confidence = 0.9`), whereas `rubric_v1.2` §2.5 explicitly bars dimension and allowed-transformation misreads from `knowledge_gap`, classifying them as `verifier_fail.misunderstanding`. Conversely, calling a transformer decoder layer without required positional embeddings (`T042`) represents a genuine API-signature `knowledge_gap`.
- **Control Lesson:** Distinguishing `misunderstanding` from `knowledge_gap` routes fixes to the right stage: **pre-execution shape and specification assertions** for the former, versus **API signature verification** for the latter.

### Case 4: External Path Contract Mismatch and Post-Hoc Test Pollution (`T021` and `T017`)
- **Observed Patterns:** In service/socket configuration (`failure_cases.md` Case 1), the agent built a working monitor endpoint and passed its own self-check, but bound a different socket path than the external verifier queried (`verifier_fail.misunderstanding`). In multi-branch Git manipulation (`T017`), the agent completed the required state but mutated checked repository state during its own post-completion verification commands (`verifier_fail.test_pollution`).
- **Control Lesson:** Self-verification steps must run **read-only (or inside a disposable copy)** and test the **exact external path and interface contract** consumed by the verifier.

---

## 6. Threats to Validity, Archival Limitations, and Engineering Implications

### 6.1 Threats to Validity and Archival Provenance Limits

1. **Single-Annotator Reference Labels and Retrospective Adjudication:** All `46` human reference labels (`human_labels.csv`) and adjudication updates were produced by a single researcher without multi-annotator blind coding or inter-rater reliability metrics ($\kappa$). While mandatory file-level evidence citations constrain arbitrary labeling, single-rater ground truth reflects one practitioner's interpretive priors.
2. **Incomplete Retention of Raw Judge Arrays and Report Bookkeeping Anomalies:** As detailed in Section 4.2 and [`../docs/diagnostic-data.md`](../docs/diagnostic-data.md), only one standalone raw judge JSON (`T026`) and `29` report-itemized conflict/relaxed-only pairs survive alongside the transcribed summary tables (`historical_counts.csv`). Full per-trial judge JSON outputs for the `25`- and `20`-trial final runs are unavailable, and both final comparison reports exhibit an internal arithmetic discrepancy (`two` listed `Relaxed-Only` matches alongside a `+1` strict-to-relaxed summary increment, plus `one` empty-primary `success` mismatch). Readers should therefore treat `88.0%/92.0%` and `70.0%/75.0%` as preserved historical report outputs rather than fully recomputable array scores, and should not assume prospective blind holdout isolation beyond what `paired_labels.csv` directly documents.
3. **Validator vs. Rubric Strictness on Secondary Labels:** While `rubric_v1.2` mandated `1–2` `l2_secondary` tags on every failed trial, early human annotations left `l2_secondary` empty on `90%` of cases (`Round 2`), and [`../historical/validate_label.py`](../historical/validate_label.py) permits empty secondary lists. Mandating secondary tags on unambiguous failures (such as clear `apt-get` hangs) increases secondary tag prevalence in batch summaries (Table 3); restricting `l2_secondary` to cases with `confidence < 0.85` would better isolate genuine multi-cause ambiguity.
4. **Diagnostic Foundation vs. Closed-Loop Agent Optimization:** The archived work establishes baseline variance characterization, taxonomy/rubric co-evolution, diagnostic agreement auditing, and `122`-trial bottleneck profiling (the **Analyze** and **Measure** phases). Post-diagnosis agent modifications and net pass-rate gains on the `29`-task benchmark test split remain prospective engineering steps rather than completed claims of this archive.

### 6.2 Engineering Controls Mapped to Empirical Bottlenecks

Translating the `122`-trial diagnostic distribution into system design yields five concrete controls prioritized by observed failure share:

| Empirical Failure Mode (`N = 122` Batch) | Observed Mechanism | Targeted Engineering Control |
| :--- | :--- | :--- |
| **`timeout.tool_hang`** (`30` primary, `24.6%`) | Unattended `apt-get` prompts, `dpkg` locks, or blocking builds stalling until `1,800 s` | Enforce per-command timeouts (`120–300 s`), `DEBIAN_FRONTEND=noninteractive`, and mid-command stall detection in the shell wrapper |
| **`timeout.slow_progress` & `stuck_loop`** (`37` & `5` combined) | Context accumulation (`> 4M` prompt tokens) and repetitive parameter tweaks with `< 2%` gain | Add periodic trajectory compaction and a circuit breaker requiring strategy reformulation after `3` stagnant cycles on the same failed assertion |
| **`verifier_fail.logic_error` & `test_pollution`** (`22` & `1` combined) | Destructive in-place reads (SQLite WAL) and state-mutating self-checks | Require copy-before-open backups on stateful inputs and read-only post-run verification |
| **`verifier_fail.misunderstanding` & `wrong_output`** (`8` & `13` combined) | Solving wrong dimensions/seeds (`10×10` vs. `30×10`) or wrong socket/file contracts | Generate executable pre-flight contract checks (exact target path, shape, and allowed equivalence) before implementation |
| **`infra.network` & `infra.daytona`** (`11` primary, `9.0%`) | Upstream HTTP `429` rate limits, connection resets, and sandbox `502` session errors | Pre-cache container images locally, apply exponential API backoff, and exclude `infra.*` from capability regression gates |

---

## 7. Conclusion

Binary pass rates on complex terminal benchmarks (`35.0%` across `117` eligible development trials and `58.6%` across `29` eligible test trials in [`../data/baseline_trials.csv`](../data/baseline_trials.csv)) establish *whether* an agent satisfied task acceptance tests, but conceal substantial repeat-attempt variance (`5` of `57` paired development tasks flipping between pass and fail at `temperature = 0`) and conflate sandbox outages, blocking shell commands, specification misreads, and destructive state mutations. At the same time, unconstrained LLM judging proved vulnerable to category collapse (`65.0%` pre-rubric strict agreement in `review_0233`, driven by false-positive `knowledge_gap` attributions).

Decoupling deterministic outcome verification from evidence-gated root-cause diagnosis—through three rounds of open-coded taxonomy refinement ([`../historical/taxonomy.md`](../historical/taxonomy.md)), explicit elimination cascades and hard negative gates ([`../historical/rubric.md`](../historical/rubric.md)), and schema validation ([`../historical/validate_label.py`](../historical/validate_label.py))—stabilized diagnostic classification (`88.0%` strict / `92.0%` relaxed on `final_development`; `70.0%` strict / `75.0%` relaxed on `final_test`, alongside `100%` `L1` agreement on all documented pairs) and enabled `122`-trial batch profiling ([`../data/diagnostics/batch-distribution.md`](../data/diagnostics/batch-distribution.md)) that pinpointed `timeout.tool_hang` (`37.0%` of non-successes) as the primary operational bottleneck. Paired with transparent archival accounting of surviving trial pairs ([`../docs/diagnostic-data.md`](../docs/diagnostic-data.md)) and portable offline triage tooling ([`../diagnostics/review_case.py`](../diagnostics/review_case.py)), the study demonstrates how structured failure attribution converts opaque benchmark runs into auditable engineering evidence.

---

## Appendix: Guide to Public Repository Artifacts

All published datasets, byte-preserved historical rules, and offline verification scripts referenced in this report can be inspected directly from the repository root (paths below are relative to `research/report.md`):

- **Baseline Trial Data & Recomputation:** [`../data/baseline_trials.csv`](../data/baseline_trials.csv) (`163` pseudonymous trial records across `5` January 8, 2026 jobs), [`../docs/baseline-data.md`](../docs/baseline-data.md) (column definitions and provenance), and [`../tools/summarize_baseline.py`](../tools/summarize_baseline.py) (recomputes Table 1 offline).
- **Diagnostic Labels, Paired Records & Scoring:** [`../data/diagnostics/human_labels.csv`](../data/diagnostics/human_labels.csv) (`46` human-annotated development trials, `T001`–`T046`), [`../data/diagnostics/paired_labels.csv`](../data/diagnostics/paired_labels.csv) (`30` surviving human–judge pair records across `22` distinct trials), [`../data/diagnostics/historical_counts.csv`](../data/diagnostics/historical_counts.csv) (transcribed summary counts from `5` comparison reports), [`../data/diagnostics/batch-distribution.md`](../data/diagnostics/batch-distribution.md) (`122`-trial January 20, 2026 aggregate distribution), [`../docs/diagnostic-data.md`](../docs/diagnostic-data.md), and [`../tools/score_labels.py`](../tools/score_labels.py).
- **Byte-Preserved Historical Diagnostic Specifications:** [`../historical/README.md`](../historical/README.md), [`../historical/taxonomy.md`](../historical/taxonomy.md), [`../historical/rubric.md`](../historical/rubric.md) (`rubric_v1.2`), [`../historical/label_template.json`](../historical/label_template.json), and [`../historical/validate_label.py`](../historical/validate_label.py).
- **Retrospective Offline Review Utility & Worked Examples:** [`../diagnostics/README.md`](../diagnostics/README.md), [`../diagnostics/review_case.py`](../diagnostics/review_case.py), [`../diagnostics/TAXONOMY.md`](../diagnostics/TAXONOMY.md), [`../diagnostics/examples/scheduler-timeout/README.md`](../diagnostics/examples/scheduler-timeout/README.md) (redacted real trial `llm-inference-batching-scheduler__yzq8aDk`), and [`../diagnostics/examples/transit-table/case_notes.md`](../diagnostics/examples/transit-table/case_notes.md).
- **Companion Case-Study Notes:** [`../docs/evaluation.md`](../docs/evaluation.md), [`../docs/workflow.md`](../docs/workflow.md), [`../docs/failure_cases.md`](../docs/failure_cases.md), and [`../assets/result_table.md`](../assets/result_table.md).
