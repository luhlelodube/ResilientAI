# ResilientAI

An Adaptive, Fault-Tolerant Distributed AI Task Scheduling and Execution Framework

Distributed Systems term project, National Dong Hwa University, Fall 2026. Author: Luhlelo Bonkhe Dube. Instructor: Prof. Shiow-yang Wu.

## Status

Planning and environment verification. Docker smoke and independent container HTTP tests passed on December 10, 2026. Application implementation, AI inference, RabbitMQ, RPC and experiments are not yet verified. No performance claims are made.

## Proposed architecture

A coordinator owns persistent task state and schedules replicated MobileNetV3 inference across independent Docker workers. XML-RPC handles control operations; RabbitMQ handles asynchronous tasks and results. Round-robin and adaptive policies will be compared. Attempt fencing, a transactional outbox and Lamport timestamps support reliability and tracing. A read-only dashboard exposes actual runtime information.

## Documentation

- [Formal proposal PDF](proposal/ResilientAI_Project_Proposal_V1.0.pdf) and [LaTeX source](proposal/ResilientAI_Project_Proposal_V1.0.tex)
- [Requirements](docs/REQUIREMENTS.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Protocol specification](docs/PROTOCOL_SPECIFICATION.md)
- [Failure model](docs/FAILURE_MODEL.md)
- [Course alignment](docs/COURSE_ALIGNMENT.md)
- [Test plan](docs/TEST_PLAN.md)
- [Experiment plan](docs/EXPERIMENT_PLAN.md)
- [Progress](docs/PROGRESS.md)
- [Decisions](docs/DECISIONS.md)
- [Environment](docs/ENVIRONMENT.md)

## Execution

Application setup and execution instructions will be added after the baseline implementation passes verification. Currently only the environment tests documented in ENVIRONMENT.md have been performed.

## Limitations

Single physical host, centralized coordinator and broker, worker-level recovery only. At most one accepted successful result is a design target, not exactly-once execution. Model and dataset licenses remain to be verified. Do not commit credentials or private academic materials to a public repository.
