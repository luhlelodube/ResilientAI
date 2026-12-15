# Course alignment V1.0

Source: Prof. Shiow-yang Wu, NDHU Distributed Systems lecture materials, Fall 2026. Mapping reflects implemented and evaluated local system.

| Lecture | Application | Implemented evidence |
|---|---|---|
| 01 Introduction | Scalability, transparency, dependability | Worker scaling and recovery |
| 02 Basic Concepts | Middleware, isolated address spaces | Independent containers |
| 03 Architectures and Models | Physical, architectural, interaction and failure models | Architecture and fault analysis |
| 04 Networking | TCP/IP, latency and throughput | Communication measurements |
| 05 Processes and OS Support | Concurrency and adaptive host selection | Overlapping execution and scheduling |
| 06 Communication | Message passing and service naming | HTTP body sizes and polling; no network traces |
| 07a RPC | Request-reply, timeout and duplicate semantics | RPC tests |
| 07b RMI | Remote interfaces and binding | Conceptual RPC/RMI comparison, no RMI implementation claim |
| 08 Indirect Communication | Queues, intermediary, acknowledgments | Confirmed routing, ACK and stale attempt tests |
| 09 Coordination | Lamport logical clocks and ownership | Lamport receive inequalities and attempt fencing |
| Semester theme | Distributed AI inference | Real model predictions |

Beyond isolated classroom exercises: adaptive scheduling comparison, transactional outbox, session/attempt fencing, controlled faults, structured distributed traces and dashboard. These are engineering extensions, not asserted novel research algorithms.

Verified December 10: independent Docker client and server communicated using hostname and HTTP over TCP (200 OK). This demonstrates environment readiness, not the full application.

## Final evidence

Phase 8 validates 71 formal measured runs, worker recovery, coordinator restart and OOM recovery, application payload volumes, and 1,000 recent event clocks (392 remote-clock events). See the consolidated analysis and test plan. The project implements XML-RPC rather than RMI, and Lamport logical clocks rather than distributed consensus or election. No claim of global causal reconstruction from timestamps alone.
