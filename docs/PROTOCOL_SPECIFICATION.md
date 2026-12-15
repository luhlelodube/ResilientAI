# Implemented protocol - V2.1

## HTTP

POST `/tasks?request_id=...&top_k=5` accepts raw image bytes (nonempty, max 10 MiB, top_k 1-1000, request ID max 128 characters). Returns HTTP 202 with task_id, worker_id and status after persistence. Identical ID/input SHA-256/top_k returns existing task; conflict 409; unknown task 404; oversized input 413; invalid parameters 422. Image decode occurs on worker. GET `/tasks/{task_id}` returns task and result without image_b64. GET `/health`, `/scheduler`, `/workers`, `/events` (1-1000 records), `/metrics`, `/dashboard` provide monitoring.

## XML-RPC (internal 9000)

- `register(worker_id, session_id, model_sha256, remote=0)` registers or refreshes matching session; conflicting online session refused.
- `heartbeat(worker_id, session_id)` refreshes monotonic last-seen.
- `claim(task_id, worker_id, session_id, attempt_id, remote)` changes matching dispatched attempt to running and returns accepted/clock.
- `renew(task_id, worker_id, session_id, attempt_id)` extends matching running lease.

Worker RPC transport timeout 5 s; heartbeat loop every 2 s. No explicit deregistration. Not all RPC operations carry clocks. A lost claim response is not guaranteed to replay the same acceptance; recovery can invalidate the attempt later.

## AMQP

Durable direct exchange `resilientai.tasks.v1`, routing key session UUID, durable queue `resilientai.worker.<session_id>` with x-expires 3600000 ms. Durable `resilientai.results.v1` receives results through default exchange. JSON UTF-8, delivery_mode 2, mandatory routing, publisher confirms, message_id=task_id, correlation_id=attempt_id. Task fields: task_id, attempt_id, worker_id, session_id, model_sha256, input_sha256, top_k, image_b64, clock. Result fields: task_id, attempt_id, worker_id, session_id, input_sha256, status, result or error, service_ms, clock. Successful result embeds model/input hashes and predictions. Worker ACK follows confirmed result publication; failed claim RPC is NACK/requeued; rejected claim is ACKed. Coordinator commits or safely rejects before ACK, malformed messages rejected without requeue. No dedicated dead-letter exchange implemented.

## Lifecycle

```mermaid
stateDiagram-v2
 [*] --> queued
 queued --> dispatched
 dispatched --> running
 running --> completed
 running --> failed: inference failure
 dispatched --> retry_pending: lost attempt
 running --> retry_pending: lost attempt
 retry_pending --> dispatched
 dispatched --> failed: budget exhausted
 running --> failed: budget exhausted
```

Queued tasks have attempt 0; each dispatch creates new attempt UUID and increments attempt count. Maximum three attempts. Waiting for capacity does not consume attempts. Recovery scan checks worker membership/session and lease. Matching running attempt is required for result commit; successful hashes checked. Terminal results cannot reopen. At most one accepted successful result is the intended invariant, not exactly-once execution. No strict lease check on every RPC/result arrival.

Lamport clock local/send increment, receive max(local, remote)+1. Persisted coordinator event maximum restored on restart; rejected claims can advance an unjournaled counter. Logical order is not wall-clock time or proof of causality in the converse direction.
