# Test plan V1.0

All application tests are pending. Record test commands, exit status, raw outputs and configuration. Do not mark PASS before evidence review.

| Test group | Acceptance evidence |
|---|---|
| Unit | Valid/invalid messages, state transitions, round-robin rotation, adaptive scores and ties, eligibility, EWMA, Lamport clocks |
| Integration | Real XML-RPC registration/claim, RabbitMQ routing and ACK/redelivery, SQLite persistence/outbox |
| End-to-end | Valid image returns prediction consistent with direct local inference |
| Concurrency | Overlapping workers; concurrent submissions and commits preserve invariants |
| Faults | Kill idle/busy worker, restart, stop heartbeat, isolate worker, all workers unavailable |
| Protocol | Lost RPC response, duplicate request, stale session, duplicate result, invalid attempt, unroutable message |
| Persistence | Restart coordinator with durable state, replay outbox safely, reconcile incomplete attempts |
| Dashboard | Counts and statuses match authoritative records |
| Regression | Previously passing tests remain passing |

For each test define setup, stimulus, expected outcome, observed outcome and evidence. Test false suspicion and stale result after reassignment. Use actual container termination for crash tests. Validate no silently lost accepted task by reconciling submitted IDs against terminal/pending states. Run destructive tests only against ResilientAI resources.
