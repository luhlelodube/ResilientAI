# Protocol specification V1.0

Proposed interfaces; exact schemas will be frozen before implementation.

## REST

POST /api/tasks accepts bounded validated image and client request ID, returns task ID only after persistence. Repeated request ID with identical input returns existing task; conflicting input is rejected. GET /api/tasks/{task_id}, /api/tasks/{task_id}/result, /api/workers, /api/metrics, /api/events, /api/system, /health and / expose status, result and monitoring.

## XML-RPC

register_worker(worker_id, session_id, capabilities), heartbeat(session_id, metrics), claim_task(task_id, attempt_id, session_id), renew_lease(task_id, attempt_id, session_id), deregister_worker(worker_id, session_id). All carry request identity and logical clock metadata. Use bounded timeouts and retries; registration and claims must be idempotent for a retried request. Separate sessions from logical worker IDs. Reject stale sessions. A transient RPC failure must not be interpreted as definitive claim rejection.

## AMQP

Direct task exchange resilientai.tasks, session-specific queues tasks.worker.<session_id>, result exchange resilientai.results and results.coordinator queue, dead-letter exchange resilientai.deadletter. Session-specific routing avoids old worker incarnations competing for new assignments. Queue lifecycle and orphan cleanup must be tested. Durable queues, persistent messages, publisher confirms, mandatory routing and manual acknowledgments. Limit message sizes and retry count.

Task and result envelopes carry schema version, message ID, task ID, attempt ID, worker ID, session ID, model version, input checksum and Lamport timestamp. Tasks carry input; results carry prediction or typed error and execution duration. Define canonical encoding and validation before coding.

## Sequence

Persist task, reserve attempt and outbox, publish, deliver, claim via RPC, infer, publish result, receive broker confirmation, ACK task. Coordinator validates current attempt and session, commits result atomically, then ACKs result. If persistence fails, do not ACK as successful. Invalid messages are safely rejected or dead-lettered. Repeated execution is possible; duplicate successful commits are not intended.

## Clocks

Increment on local/send events; on receive set C = max(C, received) + 1. Protect clock increments across threads. Include process incarnation and correlated send/receive IDs. Record actual send events separately from outbox creation; retries retain logical message identity but have traceable transmission events. Use monotonic timing for local durations, not logical timestamps.
