# Final implementation audit

Date: 2026-12-15. Audited baseline: `104aff71d02ac09c702b2b2bd22b03b40ff0d3d7`.

## Scope and evidence

The baseline source archive is the committed repository, not a live container or runtime database. Its archive integrity check passed. At that revision, the developer reported a clean working tree, no broken Python requirements and 63 passing unit tests. The consolidated experimental analysis records 71 formal runs and 5,310 measured tasks, including 36 final V2 controlled runs (3,240 tasks). The final runtime snapshot records 5,590 completed logical tasks and one deliberately failed task. These results refer to the measured V1/V2 revisions, not a new performance evaluation after the audit patch.

## Corrections included in this patch

- In `src/worker/inference.py`, bound the calculated resized image to 20,000,000 pixels before RGB conversion and resize. The prior source only bounded the encoded input and original pixel count. The original resize and crop operations are unchanged for inputs within the new limit. This prevents the demonstrated resize amplification case but does not guarantee a universal memory bound for arbitrary inputs or concurrent requests.
- Add two parameterized regression cases covering wide and tall extreme aspect ratios; assert that the resize method is never called. Record the new limit in the model manifest.
- In `compose.distributed.yaml`, add a 180-second health-check startup grace period for the coordinator. This addresses the earlier slow migration startup symptom without increasing the 512 MiB memory limit. It is a configuration allowance, not proof that all future migrations finish within it.

## Implementation and boundaries

| Area | Actual implementation and audit conclusion |
|---|---|
| Task admission | HTTP raw image bytes, nonempty payload, maximum 10 MiB, top_k 1-1000. Image decoding and pixel checks occur on the worker; invalid image content may be accepted and then fail. Standalone engine accepts up to 20 MiB. |
| Idempotence | SQLite unique request identifier and input SHA-256/top_k comparison; differing input or top_k for an existing request ID yields HTTP 409. A request without an ID is a new logical task. |
| Scheduling | Round-robin over sorted eligible workers, or minimum `(outstanding + 1) * service_ms`; EWMA alpha 0.25, deterministic tie-break, default capacity eight. Worker resource quotas are externally configured, not directly measured by the scheduler. |
| Membership | XML-RPC registration and heartbeat, two-second worker heartbeat loop and ten-second offline threshold. Same session can refresh membership. No explicit deregistration or suspect state. Temporary timeout-induced offline classification was observed and recovered. |
| Message delivery | Durable direct exchange, session-specific durable queues with expiration, durable results queue, mandatory confirmed publication, manual acknowledgements, persistent task records and transactional outbox. No claim of exactly-once execution. |
| Attempt fencing | Coordinator accepts only matching task/worker/session/attempt identity in running state; successful result additionally checks input and model hashes. Stale and duplicate terminal results are rejected. Expiration is enforced by the recovery scan, not a strict check at every RPC/result arrival. |
| Recovery | Default maximum three attempts, lease 30 seconds, renewable while running. Startup invalidates previously active attempts and retries within budget. A worker-reported inference failure is terminal, unlike a lost attempt. All-worker unavailability leaves accepted tasks queued. |
| Logical clocks | Thread-safe Lamport counters for selected task messages and durable coordinator events. Not all control RPCs carry clocks. Rejected claims can advance an unjournaled counter; restart restores the latest durable event clock, not an exhaustive history of every RPC. No assertion of global total causal order or synchronized physical clocks. |
| Broker disconnection | Coordinator has a reconnect loop; worker does not reconnect its AMQP channel in an outer loop. No automatic worker restart policy in the overlay. Manual worker restoration may be required. Broker outage recovery is not independently validated. |
| Persistence | Indexed status and request lookups, bounded eight-message outbox reads, SQL metrics. Completed payloads and events remain on disk; no retention/compaction policy. Large simultaneous payloads may still create transient memory pressure. |
| Availability and trust | Single coordinator and broker on one physical host. No consensus, HA, authentication for application HTTP/RPC or Byzantine fault handling. HTTP and broker host ports bound to localhost; trusted local demonstration only. Do not expose the service publicly. |
| Measurement | HTTP body bytes, polling, model pipeline and lifecycle durations are measured. Base64 expansion calculated from byte lengths. Exact transport-level overhead is not independently measured. |

## Verification of audit patch

In the audit environment: Python syntax compilation succeeded; all 19 persistence/scheduling/clock tests passed; 12 selected preprocessing tests passed, including the two new cases. ONNX Runtime and model assets are absent from the audit environment, so those preprocessing-only tests used an import placeholder for ONNX Runtime; they did not execute a model. The complete 65-test suite and live Docker smoke checks remain required on the developer machine. Do not relabel original V2 benchmark results as post-patch measurements.

## Remaining documentation work

README and original design documents predate much of the implementation. Synchronize actual behavior, run instructions, evidence paths, dependency versions and limitations before release. Keep the proposal as a historical design document. Third-party assets remain separately acquired using checksums; redistribution rights require review. No new scheduling benchmark is required for this narrow patch if local prediction regression and live smoke checks pass.

## Local acceptance - December 15, 2026

Committed and pushed as `d9c49c2`. Compileall, pip check, Docker Compose config and image build passed; 65 tests passed in 1.36 s; adaptive smoke 12/12 with worker distribution 5/7. Final snapshot 5,603 records, 5,602 completed, one intentionally failed, no unfinished tasks. Coordinator sampled 64.37 MiB/512 MiB after recreation. One worker temporarily offline in immediate metrics; later both online, same sessions, both logs show heartbeat timeout. Cause unresolved. Final screenshot captures both online. No new V2.1 performance benchmark claimed. Source freeze applies to application files; documentation/report preparation continues.
