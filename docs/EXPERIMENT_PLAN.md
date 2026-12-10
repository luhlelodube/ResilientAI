# Experiment plan V1.0

No measured application results yet.

| ID | Comparison | Metrics |
|---|---|---|
| E01 | Direct vs distributed inference | Prediction agreement |
| E02 | 1, 2, 4 workers | Makespan, throughput, speedup, efficiency |
| E03 | Round-robin vs adaptive | Makespan, p95 latency, assignments |
| E04 | Equal vs heterogeneous CPU limits | Utilization, load distribution |
| E05 | 10, 50, 100 concurrent submissions | Queue and end-to-end latency |
| E06 | Normal vs worker crash/restart/isolation | Detection, recovery, success rate |
| E07 | Payload sizes and controlled delay | Serialized bytes, latency, traffic counters if available |
| E08 | Duplicate/stale messages and clock checks | Rejected commits, invariant violations |
| E09 | Worker count and resource limits | CPU, memory, execution time |

Use identical model checksum, input manifest, seed/order, warm-up, thread limits and comparable configurations. Run principal performance conditions at least three times. Record workload size separately from concurrency. Measure client end-to-end duration with local monotonic clock. Report completed tasks divided by elapsed time; speedup T1/Tp; efficiency speedup/p; success rate successful/submitted. Separate payload bytes from wire traffic. Record failed and timed-out tasks, not only successful latency samples. Distinguish fixed total CPU budget from fixed per-worker resources. Single-host results do not generalize to physical clusters. Retain raw run records and report variability, not invented results.
