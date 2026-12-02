# Task Failure Analysis Rubric (Tie-break Rules)

**Version:** rubric_v1.2
**Scope:** Choosing `l2_primary` (and optionally `l2_secondary`) once `l1` is known.
**Override rule:** If this rubric conflicts with `references/taxonomy.md` or `taxonomy_v0.yaml`, **rubric wins** for tie-breaks (but tag **names** must match taxonomy exactly).

**Valid tag names (must match taxonomy):**

* `timeout.stuck_loop`, `timeout.slow_progress`, `timeout.tool_hang`, `timeout.reasoning_failure`
* `verifier_fail.misunderstanding`, `verifier_fail.knowledge_gap`, `verifier_fail.logic_error`, `verifier_fail.incomplete`, `verifier_fail.wrong_output`, `verifier_fail.test_pollution`

---

## 0) Global rules (apply to every run)

### 0.1 Evidence threshold (no evidence = no specific label)

Do **not** choose a specific `l2_primary` unless you can cite **≥2 concrete evidence items**, ideally:

* One from `verifier/ctrf.json` (failed test name + key assertion/error), and
* One from `result.json` and/or `agent/trajectory.json` (or a targeted stdout/stderr excerpt).

If borderline between two or more tags:

* Pick the best-supported one as `l2_primary`
* Put 1-2 other plausible candidates in `l2_secondary` (mandatory for failures)
* Lower `confidence` (typically 0.4–0.6; ≤0.7 if all are equally uncertain)

**l2_secondary requirements (for all failure cases):**

* Must contain 1-2 tags (array length ∈ [1, 2])
* Must NOT duplicate `l2_primary`
* All tags must share the same L1 prefix (e.g., if `l1=timeout`, only `timeout.*`; if `l1=verifier_fail`, only `verifier_fail.*`)
* Purpose: capture alternative explanations or contributing factors

### 0.2 Prevent “default bucket” collapse

* **`verifier_fail.logic_error` is NOT a default.** It is *last resort* after excluding more specific verifier_fail tags.
* **`timeout.tool_hang` is NOT “long command”.** Tool hang requires an *observation/trajectory stall after tool start*.

### 0.3 Mandatory rubric usage

Before choosing `l2_primary`, you MUST consult:

* this rubric (this file), and
* the candidate tag definitions in `references/taxonomy.md` / `taxonomy_v0.yaml`.

### 0.4 Consistency self-check (MUST PASS)

After you draft `cause` + `evidence`, validate:

* If your `cause` describes **misreading the spec / wrong target / wrong config** (seed/dimension/version/allowed transformation), then `l2_primary` **cannot** be `verifier_fail.knowledge_gap` or `verifier_fail.logic_error`.
  → Use `verifier_fail.misunderstanding` (or `verifier_fail.wrong_output` if pipeline correct but value wrong).
* If your `cause` describes “the tool never returned / trajectory stops mid-tool / waiting for command completion”, then `l2_primary` must be `timeout.tool_hang`.

If the self-check fails: **fix the label**, not the narrative.

---

## 1) Recommended decision order

### 1.1 If `l1 = verifier_fail`, check in this order

1. `verifier_fail.test_pollution`
2. `verifier_fail.misunderstanding`
3. `verifier_fail.wrong_output`
4. `verifier_fail.incomplete`
5. `verifier_fail.knowledge_gap` (**strict gate**)
6. `verifier_fail.logic_error` (**last resort**)

### 1.2 If `l1 = timeout`, check in this order

1. `timeout.tool_hang` (**strict stall gate**)
2. `timeout.stuck_loop`
3. `timeout.slow_progress`
4. `timeout.reasoning_failure`

---

## 2) verifier_fail.* tie-break rules

### 2.1 verifier_fail.test_pollution (high priority when present)

Choose `verifier_fail.test_pollution` when:

* The implementation/output was likely correct **before** agent’s verification, and
* Agent’s own tests/verification modified state the verifier checks.

Do NOT choose test_pollution when:

* The implementation was already wrong before verification, or
* You can’t point to any concrete evidence of agent-caused state mutation.

---

### 2.2 verifier_fail.misunderstanding vs verifier_fail.logic_error (the most important boundary)

**Hard rule:** If the agent misinterprets the task specification or allowed transformations (e.g., “permutation + scaling” treated as allowing linear combinations / changing dimensionality), classify as `verifier_fail.misunderstanding`, NOT `verifier_fail.logic_error`.

Choose `verifier_fail.misunderstanding` when:

* The agent pursued the **wrong objective**, built the **wrong version**, or violated a **defining requirement**.
* The agent used a **different spec/config** than the verifier expects (wrong seed, wrong dimensions, wrong target object).
* Test: “If the agent re-read the task carefully, would they realize the mistake?” → **Yes** suggests misunderstanding.

Choose `verifier_fail.logic_error` only when:

* Task semantics/spec are correct, but the implementation/workflow details are wrong
  (sequence errors, wrong conditional logic, destructive overwrite, missed safeguard, off-by-one, etc.).

---

### 2.3 verifier_fail.wrong_output vs verifier_fail.logic_error

Choose `verifier_fail.wrong_output` when:

* Output is in the expected place/format and pipeline/workflow seems correct,
* But verifier says the **value/content is wrong** (unexpected numeric value, wrong string, wrong selection).

Choose `verifier_fail.logic_error` when:

* Output is wrong because the **implementation logic is wrong**, and fixing logic/steps would plausibly yield success.

---

### 2.4 verifier_fail.incomplete

Choose `verifier_fail.incomplete` when:

* Some tests pass, some fail, and missing required functionality remains, AND
* Missing parts are not better explained by misunderstanding / knowledge_gap / test_pollution.

Do NOT choose incomplete when:

* The missing piece is clearly caused by misunderstanding (wrong objective) or knowledge gap (cannot proceed due to missing concept/API knowledge).

---

### 2.5 verifier_fail.knowledge_gap (STRICT gate; do not overuse)

`verifier_fail.knowledge_gap` is **high-threshold**. Prefer using it as `l2_secondary` unless evidence is undeniable.

#### Hard negatives (knowledge_gap is forbidden if any is true)

If the failure is explained by **spec/config misread**, then it is NOT knowledge_gap:

* wrong seed / wrong dimensions / wrong target object
* wrong interpretation of allowed transformation
* built the wrong version / ignored core requirement

In these cases choose:

* `verifier_fail.misunderstanding` (default), or
* `verifier_fail.wrong_output` if understanding/pipeline is correct but the final value is wrong.

#### Positive requirements (must have explicit proof)

Choose `verifier_fail.knowledge_gap` only if you can show at least ONE of:

* A direct excerpt where the agent states an **incorrect concept/API/tool contract** that causes failure, OR
* Repeated tool/API misuse **after** receiving a clear error signal, with no correction, OR
* Missing a mandatory parameter/format while demonstrating it doesn’t know the requirement exists.

Counterexamples (do NOT call knowledge_gap):

* “didn’t think to check something obvious”
* knew the rule but executed in the wrong order
* algorithmic mistake with correct understanding
* wrong config/spec (seed/dim/version)

#### Confidence cap for knowledge_gap

If `l2_primary = verifier_fail.knowledge_gap`:

* Cap `confidence ≤ 0.7` unless you include a direct misconception quote (or equivalent hard proof) in evidence.

---

### 2.6 verifier_fail.logic_error (LAST RESORT)

Choose `verifier_fail.logic_error` only if you have ruled out:

* `misunderstanding`, `wrong_output`, `incomplete`, `test_pollution`, and `knowledge_gap`.

Logic_error fits when:

* Understanding/spec is correct,
* Knowledge is sufficient,
* Execution is wrong (workflow/logic mistakes), and the failure is not due to output semantics alone.

---

## 3) timeout.* tie-break rules

### 3.1 timeout.tool_hang vs timeout.slow_progress (STRICT stall gate)

Choose `timeout.tool_hang` ONLY when **all** conditions hold:

1. The final meaningful trajectory event is a tool/command start, AND
2. After that tool call, there are **no further observations/outputs/steps** recorded (trajectory “stops mid-tool”), AND
3. Supporting stall evidence exists (any strengthens confidence):

   * explicit lock/stall messages (e.g., dpkg lock), blocked download, hung process
   * “waiting for command completion / polling” until timeout
   * no output for a long time

**Hard rule:** A heavy command (compile/train/download) is NOT sufficient if the trajectory continues producing outputs/steps.

Choose `timeout.slow_progress` when:

* The trajectory keeps producing new steps/outputs, and
* There is meaningful forward movement (new artifacts, new strategies, approaching success), but time is insufficient.

---

### 3.2 timeout.stuck_loop vs timeout.slow_progress

Choose `timeout.stuck_loop` when:

* There are **≥3 cycles** of the same operation pattern leading to the same failure mode, AND
* Strategy does not qualitatively change (only superficial tweaks), AND
* The core blocker is not overcome.

Choose `timeout.slow_progress` when:

* The agent changes strategies, creates artifacts, fixes distinct blockers, improves metrics,
* Work appears convergent but cannot finish in time.

**Anti-mislabel rule:** “Normal iteration” is not a stuck loop. If each iteration adds new evidence/constraints/technique class, prefer slow_progress.

---

### 3.3 timeout.reasoning_failure (only if not hang/loop/progress)

Choose `timeout.reasoning_failure` when:

* The agent already discovered the necessary pieces,
* The remaining step is synthesis/inference,
* But it repeatedly searches/reframes without performing the needed reasoning step.

Do NOT choose reasoning_failure when:

* The run is better explained by tool_hang (stall mid-command),
* stuck_loop (repetition), or
* slow_progress (genuine progress but time insufficient).

---

## 4) Confidence guidance

* **0.8–1.0:** Clear direct evidence; criteria satisfied cleanly.
* **0.6–0.8:** Good evidence; minor ambiguity.
* **0.4–0.6:** Borderline; use `l2_secondary`.
* **<0.4:** Evidence insufficient; read one more targeted excerpt (grep/tail) or mark borderline.

Special rules:

* If `l2_primary = verifier_fail.knowledge_gap`, apply the confidence cap in §2.5.
* **Borderline uncertainty cap:** If both `l2_primary` AND all tags in `l2_secondary` are borderline candidates (very uncertain which is correct), `confidence` must be ≤ 0.7. This prevents claiming high confidence when arbitrarily choosing between equally plausible options.

---

## 5) Minimal evidence pack (what to cite in `judge_label.json`)

For non-success runs, include:

* `verifier/ctrf.json`: failed test(s) + key assertion/error.
* `result.json`: exception/timeout info and any verifier summary.
* `agent/trajectory.json` excerpt tailored to the chosen tag:

  * tool_hang: last tool call + proof of no follow-up observation (or polling evidence)
  * stuck_loop: repeated cycles + repeated failure mode
  * slow_progress: strategy changes/artifacts/near-threshold tuning
  * reasoning_failure: collected pieces + failure to synthesize
  * misunderstanding: spec/config mismatch evidence (seed/dim/version/allowed transform)
  * wrong_output: correct pipeline but wrong value/content evidence
  * test_pollution: evidence agent’s verification mutated state
  * knowledge_gap: direct misconception quote / repeated misuse after clear error
