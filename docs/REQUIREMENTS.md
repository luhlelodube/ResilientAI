# Requirements traceability - V2.1

Original requirement IDs retained. Status refers to tested local scope, not production guarantees.

## Functional

| ID | Requirement  Status / evidence |
|---|------|
| FR-01 | Accept valid image inference requests  Implemented; see TEST_PLAN and phase evidence |
| FR-02 | Return a unique logical task ID for each accepted request  Implemented; see TEST_PLAN and phase evidence |
| FR-03 | Run coordinator and workers as independent network-connected processes  Implemented; see TEST_PLAN and phase evidence |
| FR-04 | Register workers dynamically via RPC  Implemented; see TEST_PLAN and phase evidence |
| FR-05 | Report heartbeats and resource information  Partial: heartbeat and service EWMA; no direct resource telemetry via RPC |
| FR-06 | Route tasks through RabbitMQ  Implemented; see TEST_PLAN and phase evidence |
| FR-07 | Perform real pretrained AI inference  Implemented; see TEST_PLAN and phase evidence |
| FR-08 | Execute tasks concurrently across workers  Implemented; see TEST_PLAN and phase evidence |
| FR-09 | Support round-robin scheduling  Implemented; see TEST_PLAN and phase evidence |
| FR-10 | Support adaptive load-aware scheduling  Implemented; see TEST_PLAN and phase evidence |
| FR-11 | Persist tasks and attempts  Implemented; see TEST_PLAN and phase evidence |
| FR-12 | Detect suspected worker failures  Offline threshold, no separate suspect state |
| FR-13 | Reassign recoverable unfinished tasks  Implemented; see TEST_PLAN and phase evidence |
| FR-14 | Prevent duplicate successful commits  Implemented; see TEST_PLAN and phase evidence |
| FR-15 | Reject invalidated attempt results  Implemented; see TEST_PLAN and phase evidence |
| FR-16 | Maintain Lamport clocks  Implemented; see TEST_PLAN and phase evidence |
| FR-17 | Record structured events  Implemented; see TEST_PLAN and phase evidence |
| FR-18 | Display real system information in a dashboard  Implemented; see TEST_PLAN and phase evidence |
| FR-19 | Provide automated correctness tests  Implemented; see TEST_PLAN and phase evidence |
| FR-20 | Support repeatable scalability benchmarks  Implemented; see TEST_PLAN and phase evidence |
| FR-21 | Support controlled fault injection  Implemented; see TEST_PLAN and phase evidence |
| FR-22 | Measure communication overhead  Application-level measurements only |
| FR-23 | Support reproducible container deployment  Implemented; see TEST_PLAN and phase evidence |
## Non-functional

| ID | Acceptance target  Status / evidence |
|---|------|
| NFR-01 | Prediction agreement with direct inference within a documented tolerance  Implemented; see TEST_PLAN and phase evidence |
| NFR-02 | Overlapping execution on independent workers  Concurrent clients and independent workers; no precise overlap trace claim |
| NFR-03 | No silent loss of accepted tasks in tested failure scenarios  Tested failure scenarios only |
| NFR-04 | At most one accepted successful result per task  Attempt fencing, tested stale result; not formal proof |
| NFR-05 | Operate with 1, 2 and 4 workers  Implemented; see TEST_PLAN and phase evidence |
| NFR-06 | Recover eligible interrupted tasks if healthy workers remain  Implemented; see TEST_PLAN and phase evidence |
| NFR-07 | Trace task attempts  Implemented; see TEST_PLAN and phase evidence |
| NFR-08 | Reproduce runs from configuration and workload manifests  Manifests and recorded configs; not bit-identical performance |
| NFR-09 | Fit verified resource budget  Verified sampled resource use; original V1 OOM corrected |
| NFR-10 | Modular documented interfaces  Implemented; see TEST_PLAN and phase evidence |
| NFR-11 | Validate inputs, bound sizes and restrict exposure  Bounded inputs and loopback exposure; trusted local only |
| NFR-12 | Avoid hard-coded host paths in containers  Implemented; see TEST_PLAN and phase evidence |
| NFR-13 | Hide worker placement from clients  Implemented; see TEST_PLAN and phase evidence |
| NFR-14 | Record scheduling and recovery decisions  Implemented; see TEST_PLAN and phase evidence |
