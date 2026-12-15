# Architecture decisions V1.0

Original decisions retained below, updated with final implementation.

| ID | Decision | Rationale |
|---|---|---|
| ADR-001 | Central coordinator and workers | Clear state authority |
| ADR-002 | Docker Compose | Reproducible isolated services |
| ADR-003 | XML-RPC | Explicit course-aligned control operations |
| ADR-004 | RabbitMQ AMQP | Indirect durable messaging |
| ADR-005 | FastAPI | External interface |
| ADR-006 | Per-session worker queues | Enforce custom scheduler decisions and isolate incarnations |
| ADR-007 | SQLite and outbox | Atomic state and publication intent |
| ADR-008 | CPU ONNX Runtime | Avoid shared GPU contention |
| ADR-009 | MobileNetV3 | Lightweight real inference; verified manifest |
| ADR-010 | Round-robin and adaptive | Controlled comparison |
| ADR-011 | Heartbeats and leases | Failure suspicion and bounded ownership |
| ADR-012 | Attempt/session fencing | Reject obsolete results |
| ADR-013 | Lamport clocks | Trace happened-before |
| ADR-014 | Polling dashboard | Limit frontend scope |
| ADR-015 | Pytest and fault injection | Evidence-based verification |
| ADR-016 | Razer Blade 14 host | User-selected test machine |
| ADR-017 | Loopback host port 8080 | Avoid previous project port 8000; verified |
| ADR-018 | Retain existing Docker allocation | 16 logical CPUs and 7.39 GiB verified |

Session-specific queues use durable routing and one-hour unused queue expiration. No distributed consensus or coordinator replication in baseline.

## Final amendments

| ID | Decision | Rationale |
|---|---|---|
| ADR-019 | Indexed SQLite task reads, bounded outbox | V1 historical payload dictionary exceeded 512 MiB; V2 recovered five unfinished tasks and retained 1,964 records |
| ADR-020 | Separate V1/V2 results | Avoid mixing implementations in final comparisons |
| ADR-021 | V2.1 resize pixel cap and 180 s startup grace | Prevent extreme aspect-ratio amplification and allow migration startup |
| ADR-022 | Freeze application after d9c49c2 | Retain verified baseline; document heartbeat and broker reconnect limitations rather than redesign |
