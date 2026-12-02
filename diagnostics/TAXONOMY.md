# Reviewing a recorded failure

The archive uses two different decisions. The run record supplies the outcome (`l1`). A reviewer proposes a cause (`l2_primary`) using additional evidence. For example, a timeout exception settles the outcome. Knowing whether the run was blocked, repeating itself, or still making progress requires observations from the run.

## Read the outcome

| L1 | Evidence in the captured record |
| --- | --- |
| `success` | Positive verifier reward. This is acceptance under the recorded checks. |
| `verifier_fail` | Zero reward and an explicit null `exception_info`. |
| `timeout` | The recorded exception type is `AgentTimeoutError`. |
| `infra` | A different typed exception interrupted the run. |
| `unknown` | The fields available do not establish another outcome. |

The project workflow checked the verifier reward first, with embedded reward as a fallback. In this adaptation a positive reward takes precedence. Missing fields produce `unknown` when the record cannot settle the outcome. Per-test counts provide context. They do not override the recorded reward.

## Choose a cause

The table follows the decision order of the archived judge rubric for verifier failures and timeouts. Order is a prompt to examine alternatives. The evidence still determines the label.

| Candidate | Discriminating evidence |
| --- | --- |
| `verifier_fail.test_pollution` | The run's own verification step changed the state later examined by the benchmark verifier. Identify the change and the affected check. |
| `verifier_fail.misunderstanding` | The recorded goal, configuration or target differs from a defining task requirement. Cite the requirement and the action or statement establishing the mismatch. |
| `verifier_fail.wrong_output` | The expected artifact and workflow are present, but a value, selection or other piece of content fails the check. Inspect the actual discrepancy. |
| `verifier_fail.incomplete` | Some required behavior is present while another required part is missing. Identify both parts. |
| `verifier_fail.knowledge_gap` | A specific misconception about a concept or interface is visible, or misuse persists after clear feedback. An incorrect result alone provides weak support. |
| `verifier_fail.logic_error` | The goal is understood and a concrete implementation step explains the failure. The rubric reserves this label until more specific explanations have been examined. |
| `timeout.tool_hang` | A last tool operation remains pending with no subsequent observation, or repeated observations show that it stays pending. A slow operation that returns is weak evidence for this label. |
| `timeout.stuck_loop` | Repeated attempts reproduce the same failure while the strategy and resulting evidence stay substantially the same. |
| `timeout.slow_progress` | The record contains new artifacts, changed strategies or measurable improvement before the time limit. Compare what changed across attempts. |
| `timeout.reasoning_failure` | The necessary information had been found but the missing inference still prevented completion. Check the three timeout alternatives first. |
| `infra.network` | An identifiable network or service connection problem interrupted execution. |
| `infra.daytona` | The exception and context attribute the interruption to the historical execution platform. |
| `unknown.insufficient_info` | The saved evidence cannot establish a more specific diagnosis. |

## Record the judgment

The historical evidence record uses `source`, `ref` and `excerpt`. Cite the failed check or exception and a separate observation that explains it. The archived judge rubric sought at least two concrete items before assigning a specific cause. For difficult cases, record the strongest alternative and why it fits less well. Confidence describes support for the primary cause. The judge rubric capped equally uncertain alternatives at 0.7; it also capped a primary knowledge-gap diagnosis at 0.7 without direct evidence of a misconception or equivalent proof.

Two source snapshots describe secondary labels differently. The workflow calls them optional; the bundled judge rubric asks for one or two distinct alternatives from the same L1 for failures. Human labels in the archive can have an empty list. Preserve these differences when comparing records. In particular, a missing secondary label is no reason to manufacture a second diagnosis.

## Worked example

The synthetic [transit case](examples/transit-table/case_notes.md) shows why an incorrect row alone does not decide between `wrong_output` and `misunderstanding`. The saved handover note identifies a switch from filtering trips to filtering routes. The [human-style label](examples/transit-table/reviewer_label.json) records that distinction and cites both observations.
