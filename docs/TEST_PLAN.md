# Verification and regression evidence

Final V2.1: `python -m pytest tests/unit -q` -> 65 passed in 1.36 s; pip check, compileall, Docker config/build and live adaptive smoke 12/12 passed (2026-12-15). Unit suite covers inference, scheduling, persistence and clocks. See `results/screenshots/06_regression_tests.webp`.

| Test | Evidence |
|---|---|
| Asset checks and standalone predictions | `results/phase2/initial_predictions.json`, manifests, Phase 2 verification |
| Broker publish/ACK and distributed RR | `scripts/verify_rabbitmq.py`, `results/phase3/integration_smoke.json` |
| Adaptive inference and membership | `results/phase4/adaptive_smoke.json`, `membership_verification.json` |
| Recovery and clocks | `results/phase8/recovery_v1.json`, `recovery_v2.json`, `final_fault_events.json` |
| OOM correction | `results/phase8/diagnostics`, `memoryfix_validation*` |
| No available workers | `results/phase8/no_workers_recovery.json` |
| Bounded retry and terminal protection | `results/phase8/max_retry_verification.json`, `max_retry_terminal_state.json` |
| Post-fault service | `results/phase8/post_fault_adaptive_smoke.json` |
| Final V2.1 smoke | `results/phase8/final_audit_smoke.json`, `final_audit_metrics.json` |
| Benchmarks and reproducibility | `results/analysis/validation_summary.json`, raw phase8 runs |
| Dashboard | `results/screenshots`, final runtime snapshots |

Benchmark verifies reference class IDs, input/model hashes and probabilities (rtol 1e-6, atol 1e-7), unique task IDs and attempt 1. Cross-platform comparison uses saved evidence, not a live Linux test suite. Exact duplicate valid result replay, ambiguous RPC response, broker outage, all network partition modes and full malformed-message matrix are not separately demonstrated. Conflicting request ID handling is implemented; not a separately reported live test. Do not infer production reliability from this suite.

Reproduction: use a separate evaluation copy and project-scoped Docker resources; preserve historical output files before rerunning scripts. `verify_recovery.py` requires two workers with TEST_TASK_DELAY_SECONDS=4 and deliberately pauses a worker/restarts coordinator. Restore delay 0 afterward. `verify_adaptive.py` requires two online workers and adaptive policy. Never remove volumes containing historical evidence.
