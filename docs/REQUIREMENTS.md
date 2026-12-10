# Requirements V1.0

All application requirements are planned.

## Functional

| ID | Requirement |
|---|---|
| FR-01 | Accept valid image inference requests |
| FR-02 | Return a unique logical task ID for each accepted request |
| FR-03 | Run coordinator and workers as independent network-connected processes |
| FR-04 | Register workers dynamically via RPC |
| FR-05 | Report heartbeats and resource information |
| FR-06 | Route tasks through RabbitMQ |
| FR-07 | Perform real pretrained AI inference |
| FR-08 | Execute tasks concurrently across workers |
| FR-09 | Support round-robin scheduling |
| FR-10 | Support adaptive load-aware scheduling |
| FR-11 | Persist tasks and attempts |
| FR-12 | Detect suspected worker failures |
| FR-13 | Reassign recoverable unfinished tasks |
| FR-14 | Prevent duplicate successful commits |
| FR-15 | Reject invalidated attempt results |
| FR-16 | Maintain Lamport clocks |
| FR-17 | Record structured events |
| FR-18 | Display real system information in a dashboard |
| FR-19 | Provide automated correctness tests |
| FR-20 | Support repeatable scalability benchmarks |
| FR-21 | Support controlled fault injection |
| FR-22 | Measure communication overhead |
| FR-23 | Support reproducible container deployment |

## Non-functional

| ID | Acceptance target |
|---|---|
| NFR-01 | Prediction agreement with direct inference within a documented tolerance |
| NFR-02 | Overlapping execution on independent workers |
| NFR-03 | No silent loss of accepted tasks in tested failure scenarios |
| NFR-04 | At most one accepted successful result per task |
| NFR-05 | Operate with 1, 2 and 4 workers |
| NFR-06 | Recover eligible interrupted tasks if healthy workers remain |
| NFR-07 | Trace task attempts |
| NFR-08 | Reproduce runs from configuration and workload manifests |
| NFR-09 | Fit verified resource budget |
| NFR-10 | Modular documented interfaces |
| NFR-11 | Validate inputs, bound sizes and restrict exposure |
| NFR-12 | Avoid hard-coded host paths in containers |
| NFR-13 | Hide worker placement from clients |
| NFR-14 | Record scheduling and recovery decisions |

Performance targets follow baseline measurement, not assumptions.
