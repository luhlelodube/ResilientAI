# Failure model and verified recovery

Timeout-based detection is suspicion, not proof of crash. Heartbeats 2 s, offline threshold 10 s, renewable lease 30 s, maximum three attempts. No separate suspect state or global task deadline. Lost attempts are invalidated and retried when capacity exists; reported inference errors are terminal. Coordinator startup invalidates previously active attempts, respecting retry budget. Input remains durable.

| Scenario | Observed evidence |
|---|---|
| Worker interruption, stale result, restart and idempotence | `results/phase8/recovery_v1.json`, `recovery_v2.json` |
| Actual coordinator OOM | `diagnostics/fixed_cpu_failure_state.json` under phase8; five unfinished tasks recovered, 1,964 records preserved |
| No workers | `no_workers_recovery.json`: queued then completed in 26.622 s |
| Three SIGKILL attempts | `max_retry_verification.json`, `max_retry_terminal_state.json`: terminal failed after 36.610 s; no fourth attempt after workers returned |
| Normal operation after faults | `post_fault_adaptive_smoke.json`: 12/12 |
| Final audited runtime | 5,602 completed, one intentional failure, no unfinished tasks |

Safety goals: unique logical IDs, one current attempt, assigned session ownership, stale-result rejection, terminal immutability, at most one accepted successful result, durable commit before ACK, traceable accepted tasks, capacity reservations, increasing Lamport receive clocks. Tested scenarios support these goals; not formal proof for arbitrary failures.

Worker and coordinator may experience transient heartbeat timeouts. Both workers recovered without restart in observed cases. Exact cause unresolved. Coordinator reconnects to broker; worker has no outer AMQP reconnect loop or automatic restart policy. Broker outage, network partition, permanent disk loss, host failure and Byzantine faults are not comprehensively tested. Single coordinator/broker are availability bottlenecks. Historical queues expire when unused for an hour; old ready messages may remain temporarily. Do not equate queue count with active workers. No retention policy for historical task payloads/events. Trusted local service, no public authentication.
