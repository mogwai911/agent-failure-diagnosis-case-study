# Judge Label Distribution Report

**Run**: 2026-01-19__10-44-16  
**Total Trials**: 122  
**Generated**: 2026-01-20

---

## L1 Distribution

| L1 Type | Count | Percentage |
|---------|------:|----------:|
| success | 41 | 33.6% |
| timeout | 39 | 32.0% |
| verifier_fail | 31 | 25.4% |
| infra | 11 | 9.0% |

## L2 Primary Distribution

| L2 Primary | Count | Percentage |
|-----------|------:|----------:|
| timeout.tool_hang | 30 | 24.6% |
| verifier_fail.knowledge_gap | 8 | 6.6% |
| verifier_fail.misunderstanding | 7 | 5.7% |
| verifier_fail.logic_error | 7 | 5.7% |
| infra.network | 7 | 5.7% |
| verifier_fail.wrong_output | 6 | 4.9% |
| timeout.slow_progress | 5 | 4.1% |
| timeout.stuck_loop | 4 | 3.3% |
| infra.daytona | 4 | 3.3% |
| verifier_fail.incomplete | 2 | 1.6% |
| verifier_fail.test_pollution | 1 | 0.8% |

## L2 Distribution (Primary + Secondary)

All L2 tags appearing in either primary or secondary positions:

| L2 Tag | Total Appearances | Percentage |
|--------|------------------:|----------:|
| timeout.slow_progress | 37 | 30.3% |
| timeout.tool_hang | 31 | 25.4% |
| verifier_fail.logic_error | 22 | 18.0% |
| verifier_fail.wrong_output | 13 | 10.7% |
| verifier_fail.knowledge_gap | 12 | 9.8% |
| infra.network | 12 | 9.8% |
| verifier_fail.misunderstanding | 8 | 6.6% |
| verifier_fail.incomplete | 8 | 6.6% |
| infra.daytona | 7 | 5.7% |
| timeout.reasoning_failure | 6 | 4.9% |
| timeout.stuck_loop | 5 | 4.1% |
| verifier_fail.test_pollution | 1 | 0.8% |

## L2 Primary Distribution by L1

### infra

| L2 Primary | Count |
|-----------|------:|
| infra.network | 7 |
| infra.daytona | 4 |

### timeout

| L2 Primary | Count |
|-----------|------:|
| timeout.tool_hang | 30 |
| timeout.slow_progress | 5 |
| timeout.stuck_loop | 4 |

### verifier_fail

| L2 Primary | Count |
|-----------|------:|
| verifier_fail.knowledge_gap | 8 |
| verifier_fail.misunderstanding | 7 |
| verifier_fail.logic_error | 7 |
| verifier_fail.wrong_output | 6 |
| verifier_fail.incomplete | 2 |
| verifier_fail.test_pollution | 1 |

## Confidence Statistics

- **Average**: 0.886
- **Min**: 0.650
- **Max**: 1.000

### Confidence Ranges

| Range | Count |
|-------|------:|
| [0.0, 0.4) | 0 |
| [0.4, 0.6) | 0 |
| [0.6, 0.8) | 32 |
| [0.8, 1.0) | 44 |
| [1.0] | 46 |

## Key Findings

1. **Success Rate**: 33.6% of tasks completed successfully
2. **Most Common Primary Failure**: timeout.tool_hang (30 cases)
3. **High Confidence**: 90/122 labels (73.8%) have confidence ≥ 0.8
4. **Infrastructure Issues**: Only 9.0% of failures attributed to infrastructure

## Secondary Tag Impact

Tags with significant presence in secondary positions:

| Tag | Primary Count | Total (Primary + Secondary) | Secondary Contribution |
|-----|-------------:|---------------------------:|-----------------------:|
| infra.daytona | 4 | 7 | 3 |
| infra.network | 7 | 12 | 5 |
| timeout.reasoning_failure | 0 | 6 | 6 |
| timeout.slow_progress | 5 | 37 | 32 |
| timeout.stuck_loop | 4 | 5 | 1 |
| timeout.tool_hang | 30 | 31 | 1 |
| verifier_fail.incomplete | 2 | 8 | 6 |
| verifier_fail.knowledge_gap | 8 | 12 | 4 |
| verifier_fail.logic_error | 7 | 22 | 15 |
| verifier_fail.misunderstanding | 7 | 8 | 1 |
| verifier_fail.wrong_output | 6 | 13 | 7 |
