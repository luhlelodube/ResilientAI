# Executed experimental design

Three fixed sample images (dog, cat, parrots), MobileNetV3-Small-075 CPU inference, same verified model/input hashes. One physical host. Standalone Phase 2: 300 measured sequential tasks, 30 warm-ups, 53.17 tasks/s, mean pipeline 18.46 ms. Not directly comparable to concurrent distributed end-to-end timing.

| Dataset | Runs | Measured tasks |
|---|---:|---:|
| V1 homogeneous (1/2/4 workers, 30 requests, concurrency 8) | 18 | 540 |
| V1 heterogeneous (0.25/1 CPU, 90 requests, concurrency 16) | 6 | 540 |
| V1 fixed total CPU (incomplete due to OOM) | 8 | 720 |
| V2 memory stress validation | 3 | 270 |
| V2 fixed total CPU (1/2/4 workers, total 1 CPU) | 18 | 1,620 |
| V2 homogeneous (2/4 workers, 1 CPU each) and heterogeneous (2 workers, 0.25/1 CPU) | 18 | 1,620 |
| Total formal | 71 | 5,310 |

Initial 30-task smoke excluded. Final V2 controlled runs: 36, 3,240 measured tasks, 90 requests/run, concurrency 16, three repetitions/configuration/policy. Equivalent one-worker baseline reused. Warm-up max(3, workers*3) per invocation. Both policies evaluated; CPU quotas verified by Docker inspect; worker memory 512 MiB each so total worker memory is not fixed. Coordinator 1 CPU/512 MiB, broker 1 CPU/1 GiB. V2.1 only regression and 12-task smoke validation, no new performance claims.

Throughput = completed / measured elapsed time; arithmetic mean and sample SD of three run throughputs. Pool 270 client durations per configuration for percentiles, not mean of run percentiles. Client durations monotonic and include polling; coordinator duration uses recorded wall-clock differences; worker pipeline is not full service duration. HTTP body bytes include POST and all poll responses; Base64 size exact from input lengths; no AMQP/RPC wire measurement. 36-run totals: 1,125,426,960 upload bytes, 27,789,944 response bytes, 1,500,577,920 calculated Base64 bytes, mean 17.082 polls/task.

Primary results: `results/analysis/ANALYSIS.md`, CSVs and figures. Best observed V2 mean throughput 11.38 tasks/s, two adaptive workers at total 1 CPU. Adaptive directs 183/270 tasks to full CPU worker versus RR 135/270; modest throughput gain and higher pooled P95. No universal advantage or statistical significance claim. Limits: repeated three images, three runs/configuration, sequential nonrandomized order, growing database and shared host; sampled memory is not peak. Original V1 incomplete run excluded from formal successful totals but failure retained as evidence.
