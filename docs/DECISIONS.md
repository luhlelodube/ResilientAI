# Architecture decisions V1.0

Provisional baseline. Revise through explicit decision records if tests require changes.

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
| ADR-009 | MobileNetV3 | Lightweight real inference; artifact pending |
| ADR-010 | Round-robin and adaptive | Controlled comparison |
| ADR-011 | Heartbeats and leases | Failure suspicion and bounded ownership |
| ADR-012 | Attempt/session fencing | Reject obsolete results |
| ADR-013 | Lamport clocks | Trace happened-before |
| ADR-014 | Polling dashboard | Limit frontend scope |
| ADR-015 | Pytest and fault injection | Evidence-based verification |
| ADR-016 | Razer Blade 14 host | User-selected test machine |
| ADR-017 | Loopback host port 8080 | Avoid previous project port 8000; pending recheck |
| ADR-018 | Retain existing Docker allocation | 16 logical CPUs and 7.39 GiB verified |

Session-specific queues refine the earlier per-worker proposal; exact routing and cleanup are pending protocol review. No distributed consensus or coordinator replication in baseline.
