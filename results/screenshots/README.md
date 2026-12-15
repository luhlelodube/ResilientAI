# Final runtime screenshot evidence

Captured December 15, 2026, after V2.1 audit; original WebP bytes preserved. These are snapshots, not continuous measurements.

| File | Evidence |
|---|---|
| 01_dashboard_overview.webp | 5,603 total, 5,602 completed, 2 online, clock 29,735, 10 lost attempts, 2 rejected results |
| 02_docker_deployment.webp | Broker, coordinator, two worker containers running |
| 03_fastapi_interface.webp | Seven API operations; historical Phase 5-6 title |
| 04_rabbitmq_queues.webp | Result queue and session-specific queues; 39 historical/current queues, not 39 active workers; one visible ready message |
| 05_lamport_event_journal.webp | Recent task events in reverse chronological display order |
| 06_regression_tests.webp | Compileall, pip check and 65 passing tests |
| 07_worker_registry.webp | Two online workers, session counts 5/7, EWMA 20.74/23.35 ms, no unfinished tasks, one deliberate failed task |

Do not publish raw screenshot evidence if personal paths or browser profile details are inappropriate. For report layout, crop browser chrome or use PNG copies without altering the displayed evidence. The image tag phase3 is historical; actual source revision is d9c49c2.
