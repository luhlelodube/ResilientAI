# Architecture V1.0

Proposed, not implemented. One coordinator, one RabbitMQ broker, three default workers on a private Docker network. Scale to one, two and four workers in experiments.

## Logical model

```mermaid
flowchart TD
 C[Client / dashboard] --> A[Coordinator REST API]
 A --> S[Scheduler and task manager]
 S --> D[(SQLite state and outbox)]
 D --> P[Outbox publisher]
 P --> B[RabbitMQ task exchange]
 B --> W1[Worker 1]
 B --> W2[Worker 2]
 B --> W3[Worker 3]
 W1 --> R[Result queue]
 W2 --> R
 W3 --> R
 R --> S
 W1 -. XML-RPC .-> S
 W2 -. XML-RPC .-> S
 W3 -. XML-RPC .-> S
```

## Responsibilities

Coordinator is the sole database owner. Its REST API accepts and retrieves tasks; XML-RPC handles membership and claims; scheduler reserves capacity atomically; recovery invalidates attempts; result consumer validates and commits; outbox publisher checks routing and confirmation. Workers own local model replicas, one execution slot each, independent heartbeat activity and logical clocks. Broker routes to dedicated worker queues. Dashboard polls read-only endpoints.

## Physical model

Single Razer host, WSL2 and Linux containers. Host API bind 127.0.0.1:8080 to internal 8000; RPC 9000 and AMQP 5672 internal only; management 15672 loopback if needed. Ports require final check. Persistent coordinator and broker volumes are project-scoped.

## Scheduling

Round-robin rotates among healthy eligible sessions. Adaptive score = (outstanding + 1) * estimated service time + estimated communication cost. Lowest score wins; deterministic tie-breaking. Update service estimates with EWMA. Define cold-start values and alpha in configuration before benchmarks. Both policies share eligibility and atomic reservations. Proposed outstanding limit 8, prefetch 1, one inference slot. If no worker is eligible, keep task queued until deadline.

## State and data

Tasks, attempts, worker sessions, outbox and events are separate tables. Persist accepted input or an immutable durable input reference so retries can reconstruct it. Task transitions: QUEUED -> DISPATCHED -> RUNNING -> COMPLETED; dispatch or execution failure -> RETRY_PENDING -> QUEUED or FAILED. Terminal states cannot reopen. Use transactionally conditional updates and unique constraints. A task state update and its outgoing message are recorded in one transaction. Publisher confirmation and mandatory routing checks precede marking outbox sent.

## Model and resources

CPU ONNX Runtime and pretrained MobileNetV3 proposed. Exact variant, artifact checksum, label map, preprocessing and licenses pending. One inference thread initially; control inter-op threads and CPU quotas consistently. Docker currently reports 16 CPUs and 7.39 GiB memory; no resource changes required before measurement.
