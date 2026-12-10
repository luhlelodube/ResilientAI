# Failure model V1.0

Target worker crashes, restarts, communication omissions, delayed messages, duplicate delivery and controlled worker isolation. Timeouts indicate suspicion, not proof of crash. Coordinator and broker are single points of failure; permanent host or broker failure, Byzantine faults and high availability are excluded.

## Recovery

Heartbeat 2 s, suspicion 6 s, offline 10 s, execution lease 30 s, maximum 3 attempts are provisional. Define separate dispatch timeout, task deadline and lease renewal policy before implementation. Exclude suspected workers from new work. Atomically invalidate expired attempts, then requeue eligible tasks with new attempt IDs. Do not consume attempts merely waiting for workers. Use bounded retries. Reject expired results even if old workers continue computing. On coordinator restart, reconcile incomplete tasks and outbox records; do not reuse persisted monotonic deadlines blindly.

## Invariants

1. Unique logical task IDs.
2. At most one currently valid attempt per task.
3. Only assigned session can claim an attempt.
4. Stale attempts cannot overwrite current results.
5. Completed tasks never return to execution.
6. At most one accepted successful result per task.
7. ACK result only after durable commit or confirmed safe rejection.
8. Accepted tasks remain traceable to current or terminal state.
9. Atomic scheduling respects outstanding limits.
10. Lamport receive timestamp exceeds matching send timestamp.

Safety targets depend on durable coordinator storage and correct atomic operations. Liveness depends on healthy workers, available broker and coordinator, bounded workload and retry/deadline policies. No exactly-once physical execution claim.
