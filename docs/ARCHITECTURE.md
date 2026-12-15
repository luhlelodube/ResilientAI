# Implemented architecture - V2.1

Source checkpoint: `d9c49c2`. One coordinator, one RabbitMQ broker, normally two workers; experiments use one, two and four. All run on one physical Razer host under Docker Desktop/WSL2.

```mermaid
flowchart LR
 C[HTTP client / dashboard] --> A[FastAPI coordinator]
 A --> D[(SQLite tasks, outbox, events)]
 A --> B[Durable direct exchange]
 B --> Q1[Session queue 1]
 B --> Q2[Session queue 2]
 Q1 --> W1[CPU inference worker 1]
 Q2 --> W2[CPU inference worker 2]
 W1 --> R[Durable result queue]
 W2 --> R
 R --> A
 W1 -. XML-RPC .-> A
 W2 -. XML-RPC .-> A
```

Coordinator is sole SQLite owner; a shared reentrant lock protects state operations. HTTP admission persists raw input encoded in Base64. Scheduler reserves worker capacity and writes dispatch intent and event atomically. A broker thread performs recovery, scheduling, confirmed publication and result consumption. Registry is in memory, rebuilt by worker registration after restart. SQLite uses WAL and FULL synchronous mode; V2 indexes status and finish time, retrieves individual task bodies and bounds outbox reads to eight. Tables are tasks, outbox and events, not separate worker or attempt tables.

Workers have one sequential inference loop, local ONNX CPU model and separate heartbeat thread. Model/input hashes and session identity are checked. They use basic_get with manual acknowledgement; configured prefetch does not itself enforce concurrency for basic_get. Coordinator tracks up to eight outstanding reservations per worker. Dashboard polls authoritative read endpoints.

Eligibility: online, available reservation capacity, matching pinned model hash for retries. Round-robin uses sorted worker IDs and rotating cursor. Adaptive chooses minimum `(outstanding + 1) * service_ms`, tie-break by worker ID; EWMA alpha 0.25, initial 18.46 ms. Service sample includes decoding, verification and pipeline (including injected delay), excludes result publication. No explicit CPU quota or network cost input.

Host ports: HTTP 127.0.0.1:8080 -> 8000, AMQP 127.0.0.1:5672, management 127.0.0.1:15672. XML-RPC 9000 internal. Project bridge network, named coordinator and broker volumes, read-only models mount. Coordinator and each worker 512 MiB, default 1 CPU; broker 1 GiB, 1 CPU. V2.1 adds 180 s startup grace period. See failure model for limits.
