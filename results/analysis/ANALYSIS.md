# ResilientAI - Consolidated experimental analysis

Evidence checkpoint: 78cbede. Source: ResilientAI_Experimental_Evidence.zip.

## Validation

71 formal runs, 5,310 measured tasks; 72 runs and 5,340 unique task IDs including the initial smoke run. 36 final V2 runs (3,240 tasks). All recorded benchmark attempts equal one. Twelve V2 coordinator snapshots healthy and not OOM-killed. Latest 1,000 event clocks strictly increasing; 392 recorded remote-clock events satisfy the receive inequality.

## Final V2 results

| Configuration | Policy | Workers | Mean throughput | Sample SD | Mean latency (ms) | Pooled P95 (ms) | Pooled P99 (ms) |
|---|---|---:|---:|---:|---:|---:|---:|
| v2_fixed_cpu | adaptive | 1 | 10.86 | 0.10 | 1405.91 | 2001.90 | 2341.31 |
| v2_fixed_cpu | adaptive | 2 | 11.38 | 0.02 | 1347.96 | 2062.11 | 2182.97 |
| v2_fixed_cpu | adaptive | 4 | 10.72 | 0.37 | 1419.83 | 2014.43 | 2680.17 |
| v2_fixed_cpu | round_robin | 1 | 10.82 | 0.28 | 1419.66 | 2118.06 | 2396.13 |
| v2_fixed_cpu | round_robin | 2 | 11.09 | 0.09 | 1385.37 | 2166.96 | 2409.19 |
| v2_fixed_cpu | round_robin | 4 | 11.03 | 0.15 | 1387.39 | 1923.74 | 2325.11 |
| v2_heterogeneous | adaptive | 2 | 10.78 | 0.35 | 1421.35 | 2175.77 | 2541.76 |
| v2_heterogeneous | round_robin | 2 | 10.62 | 0.10 | 1445.85 | 2037.11 | 2532.59 |
| v2_homogeneous | adaptive | 2 | 10.62 | 0.50 | 1437.17 | 2225.68 | 2382.55 |
| v2_homogeneous | adaptive | 4 | 10.56 | 0.11 | 1453.14 | 2018.57 | 2264.12 |
| v2_homogeneous | round_robin | 2 | 9.92 | 0.74 | 1551.38 | 2344.19 | 2757.66 |
| v2_homogeneous | round_robin | 4 | 11.01 | 0.18 | 1396.60 | 1989.81 | 2404.00 |

Throughput is arithmetic mean of run throughput, SD is sample SD across three runs. Latency percentiles are pooled over 270 task records per configuration. One-worker fixed CPU baseline is also the equivalent homogeneous baseline, not a second independent sample. No statistical significance claim.

## Application-level communication

Final V2 HTTP upload bytes: 1,125,426,960; HTTP response body bytes: 27,789,944; exact Base64 image bytes calculated as 4*ceil(n/3): 1,500,577,920. Total status polls: 55,346. Mean polls per task: 17.082. Excludes warmups and validation-only runs. No direct AMQP/RPC wire measurements.

## Findings

Adaptive heterogeneous distribution: V1 190/270 and V2 183/270 to 1 CPU worker, compared with 135/270 under round-robin in both versions. V2 heterogeneous throughput improves about 1.5%, but pooled P95 increases about 6.8%. No universal policy advantage. Fixed CPU best observed mean throughput is two adaptive workers. Single physical host, sequential nonrandomized order, growing database, three repeated images and three repetitions per group limit inference.

## Reliability

Recovery script recorded 13.704 s (V1) and 13.500 s (V2). The no-worker task completed after 26.622 s including deliberate unavailability. Three SIGKILL attempts reached terminal failure after 36.610 s and remained terminal after workers returned. Final metrics 5,590 completed, one intentional failure, 5,591 total. Snapshot memory measurements are not peak measurements.

## Reproduction

Install NumPy and Matplotlib in an analysis environment. From repository root: `python scripts/analyze_evidence.py <archive> --output results`. The script reads the archive without modifying it. CSV files and figures are generated under results/analysis and results/figures.
