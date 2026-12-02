# Task Failure Analysis Taxonomy Reference

This document contains the complete L1/L2 classification taxonomy for task failure analysis.

## L1 Classification (Primary Status)

| L1 Type | Description | Criteria |
|---------|-------------|----------|
| `success` | Task completed successfully | reward = 1 or reward > 0, or all tests pass |
| `timeout` | Agent execution timed out | `result.json.exception_info.exception_type == "AgentTimeoutError"` |
| `verifier_fail` | Verifier returned failure | reward = 0, `exception_info == null` |
| `infra` | Infrastructure/environment error | `exception_info != null` and not a timeout |
| `unknown` | Cannot classify | Insufficient information |

---

## L2 Classification (Failure Root Cause)

### timeout.* Tags

#### timeout.stuck_loop
- **Definition:** Agent stuck in repetitive loop, executing same failed operations repeatedly
- **Evidence Rules:**
  - Same or very similar operations appear many times in trajectory
  - Each iteration fails in the same way
  - Agent doesn't change strategy despite repeated failures
- **Examples:**
  - Repeatedly trying to download from different sources, each returning HTML instead of file
  - Running same test multiple times without fixing underlying issue
- **Counterexamples:**
  - Iterative improvements with different approaches (→ slow_progress)
  - Normal retry behavior (2-3 attempts)

#### timeout.slow_progress
- **Definition:** Agent making progress but too slow, unable to complete within time limit
- **Evidence Rules:**
  - Trajectory shows agent moving in correct direction
  - Task complexity high, reasonable execution time exceeds limit
- **Counterexamples:**
  - Agent stuck in loop (→ stuck_loop)

#### timeout.tool_hang
- **Definition:** A tool call or command execution takes too long causing timeout
- **Evidence Rules:**
  - Trajectory has no more records after a certain tool_call
  - Long-running commands (e.g., large compilation, download)
- **Counterexamples:**
  - Long-running commands that complete normally

#### timeout.reasoning_failure
- **Definition:** Agent has all necessary information but lacks reasoning ability to synthesize solution
- **Evidence Rules:**
  - Agent discovered all required pieces of information
  - Solution requires simple logical inference or combination
  - Agent repeatedly searches for 'complete' solution instead of reasoning from pieces
  - Successful runs show reasoning step that this run lacks
- **Counterexamples:**
  - Missing information or tools (→ slow_progress or knowledge_gap)
  - Reasoning was attempted but wrong (→ logic_error if task completed)

---

### verifier_fail.* Tags

#### verifier_fail.misunderstanding
- **Definition:** Agent fundamentally misunderstood the task objective or core requirements
- **Evidence Rules:**
  - Agent executed a different goal than task requires
  - Agent's behavior shows consistent misinterpretation from start
  - Key task constraints were ignored or misinterpreted
  - Test: If agent re-read task carefully, would they realize the error? If yes → misunderstanding
- **Examples:**
  - Extracted basis vectors instead of full weight matrix (misread 'equal up to permutation')
  - Thought task requires X when it actually requires Y
- **Counterexamples:**
  - Understood correctly but lacked domain knowledge (→ knowledge_gap)
  - Understood correctly but implemented wrong (→ logic_error)
  - Made incorrect choice with correct understanding (→ wrong_output)

#### verifier_fail.knowledge_gap
- **Definition:** Agent lacks domain-specific knowledge (API/tool/concept) required to complete the task
- **Evidence Rules:**
  - Must prove agent fundamentally misunderstands a specific concept/API/tool
  - Not just 'didn't think to check', but 'doesn't know the rule/requirement exists'
  - Requires strict evidence showing knowledge deficit rather than logic error
  - Test: Would an expert with same tools but proper knowledge succeed? If yes → knowledge_gap
- **Examples:**
  - Used readInt32LE instead of readUInt32LE (doesn't understand signedness matters for memory values)
  - Extracted .orig.tar.xz thinking it contains debian/ directory (doesn't understand Debian package structure)
  - Selected shapes by frequency without ensuring max coverage (doesn't understand coverage is a hard constraint)
- **Counterexamples:**
  - Agent knows the rule but forgot to validate (→ logic_error or incomplete)
  - Made algorithmic mistake with correct understanding (→ logic_error)
  - Didn't think to check something obvious (→ logic_error, not knowledge gap)

#### verifier_fail.logic_error
- **Definition:** Agent understands task and has necessary knowledge, but makes logical/workflow errors during implementation
- **Evidence Rules:**
  - Agent has the knowledge/understanding but makes wrong decision in execution
  - Correct approach exists and agent knows it, but implements incorrectly
  - Correct steps were overwritten or corrupted by wrong operations
  - Missed a validation step that would have caught the error
- **Examples:**
  - Extracted tarball after apt-get source, overwriting the debian/ directory (knows both tools but wrong sequence)
  - Calculated correct value but assigned to wrong variable
  - Implemented correct logic but with off-by-one error
- **Counterexamples:**
  - Complete misunderstanding of task (→ misunderstanding)
  - Lacks knowledge of tool/concept (→ knowledge_gap)
  - Missing functionality entirely (→ incomplete)

#### verifier_fail.incomplete
- **Definition:** Agent did not complete all task requirements, partial functionality missing
- **Evidence Rules:**
  - Some tests pass, some fail
  - Agent believes task is done but actually missing some steps
  - Missing functionality is not due to logic_error or knowledge_gap
- **Counterexamples:**
  - Task was never started
  - Partial completion caused by logic error (→ logic_error)

#### verifier_fail.wrong_output
- **Definition:** Agent completed task with correct format but semantically wrong content
- **Evidence Rules:**
  - Technical implementation is correct (right format, right location)
  - Output content is factually incorrect or semantically wrong
  - Agent made correct calculations but chose/outputted wrong result
- **Examples:**
  - Retrieved Line 14 instead of Line 2 (computation correct, selection wrong)
  - Output 'HELLOWORLD' instead of 'flag{...}' (pattern analysis wrong)
- **Counterexamples:**
  - Functionality itself is wrong (→ logic_error)
  - Format or structure is wrong (→ logic_error)

#### verifier_fail.test_pollution
- **Definition:** Agent's testing or verification actions modified the system state, contaminating the final output
- **Evidence Rules:**
  - System implementation is functionally correct
  - Agent performed tests/verification after completing the task
  - These tests modified the state that the verifier checks
  - Evidence shows correct state existed before agent's tests
- **Counterexamples:**
  - Implementation itself was wrong (→ logic_error or other tags)
  - Output was wrong from the start (→ wrong_output)

---

### infra.* Tags

#### infra.network
- **Definition:** Network connection issues caused failure, including API calls, rate limits, connection errors
- **Evidence Rules:**
  - exception_info contains network-related errors (APIConnectionError, RateLimitError, ConnectError, etc.)
  - API calls failed (e.g., rate limit 429, connection timeout, TLS handshake failure)
  - Download or network operations failed
- **Examples:**
  - Rate limit error (HTTP 429) when calling LLM API
  - Connection error during TLS handshake through HTTP proxy
  - Server disconnected during API request
- **Counterexamples:**
  - Network works but resource does not exist (404)

#### infra.daytona
- **Definition:** Daytona platform service errors
- **Evidence Rules:**
  - DaytonaError in exception_info
  - Session creation failures (ServerDisconnectedError, HTTP 502 Bad Gateway)
  - Daytona toolbox API failures
- **Examples:**
  - Failed to create session: Server disconnected
  - Failed to create session: (502) Bad Gateway
  - Daytona service unavailable or overloaded
- **Counterexamples:**
  - Errors caused by agent's incorrect usage of tools

---

### unknown.* Tags

#### unknown.insufficient_info
- **Definition:** Cannot determine failure cause due to insufficient information in logs/trajectory
- **Evidence Rules:**
  - Critical information missing from available files
  - Trajectory or logs incomplete or corrupted
- **Counterexamples:**
  - Errors that can be clearly classified with available information

---
