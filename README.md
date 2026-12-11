
# ResilientAI

An Adaptive, Fault-Tolerant Distributed AI Task Scheduling and Execution Framework

Distributed Systems term project, National Dong Hwa University, Fall 2026.

**Author:** Luhlelo Bonkhe Dube

**Instructor:** Prof. Shiow-yang Wu

## Project overview

ResilientAI investigates distributed execution of AI inference workloads across independent worker processes. The proposed framework combines asynchronous task communication, adaptive scheduling, persistent task state, failure recovery and distributed event tracing.

The project uses genuine pretrained image classification rather than simulated AI computation.

## Development status

Updated December 11, 2026.

| Phase | Description | Status |
|---|---|---|
| P0 | Proposal and architecture | Complete |
| P1 | Environment verification | Complete |
| P2 | AI model and workload verification | Complete |
| P3 | Distributed execution baseline | Pending |
| P4 | Scheduling and dynamic membership | Pending |
| P5 | Persistence and failure recovery | Pending |
| P6 | Logical clocks and event tracing | Pending |
| P7 | Monitoring dashboard | Pending |
| P8 | Experimental evaluation | Pending |
| P9 | Final report and documentation | Pending |
| P10 | Demonstration and submission | Pending |

## Verified AI implementation

- MobileNetV3-Small-075 pretrained on ImageNet-1K.
- FP32 ONNX model with 1,000 output categories.
- ONNX Runtime CPU execution.
- SHA-256 model and classification label verification.
- Reusable inference session.
- RGB, grayscale and RGBA preprocessing.
- Top-k classification probabilities.
- Input size validation.
- Structured JSON results and processing measurements.
- Windows and Linux Docker execution.
- Non-root container execution.
- Cross-platform prediction consistency.

## Preliminary benchmark

Measured on a Razer Blade 14 with an AMD Ryzen 9 6900HX, using one sequential inference engine.

| Metric | Result |
|---|---:|
| Unique images | 3 |
| Warm-up requests | 30 |
| Measured requests | 300 |
| Completed requests | 300 |
| Throughput | 53.17 tasks/s |
| Mean processing time | 18.46 ms |
| Median processing time | 12.61 ms |
| P95 processing time | 39.59 ms |
| P99 processing time | 41.56 ms |
| Mean neural network inference | 2.45 ms |
| Automated correctness tests | 44/44 passed |

These are preliminary standalone CPU measurements, not distributed scalability results or representative classification accuracy measurements.

## Proposed architecture

A coordinator owns persistent task state and schedules replicated MobileNetV3 inference across independent Docker workers.

XML-RPC handles control operations. RabbitMQ handles asynchronous tasks and results.

Round-robin and adaptive policies will be compared. Attempt fencing, a transactional outbox and Lamport timestamps support reliability and tracing.

A read-only dashboard will expose runtime information.

The distributed components remain under development.

## Requirements

- Python 3.12
- Git
- Docker Desktop or compatible Docker Engine
- Internet access for initial dependency and asset acquisition

GPU acceleration is not required.

## Windows setup

Create and activate a virtual environment:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install the verified Windows dependencies:

```powershell
python -m pip install -r requirements-windows.lock.txt
python -m pip check
```

Acquire and verify the required assets:

```powershell
python scripts/acquire_assets.py
```

Third-party model weights, classification labels and raw images are acquired separately rather than redistributed through this repository.

## Standalone inference

```powershell
python -m src.worker.inference data/raw/dog.jpg data/raw/cat.jpg data/raw/parrots.png --top-k 5
```

The inference module returns classification labels, probabilities, model identity, input fingerprints and timing measurements.

## CPU benchmark

```powershell
python -m experiments.benchmark_inference --iterations 100 --warmup 10
```

Benchmark statistics and individual request records are written to:

`results/phase2/cpu_benchmark.json`

## Docker inference

Build the verified Linux image:

```powershell
docker build -f docker/Dockerfile.inference -t resilientai-inference:phase2 .
```

Resolve local asset directories:

```powershell
$ModelsPath = (Resolve-Path ".\models").Path
$DataPath = (Resolve-Path ".\data").Path
```

Execute offline containerized inference:

```powershell
docker run --rm `
    --network none `
    --cpus 1 `
    --memory 512m `
    --mount "type=bind,source=$ModelsPath,target=/app/models,readonly" `
    --mount "type=bind,source=$DataPath,target=/app/data,readonly" `
    resilientai-inference:phase2 `
    data/raw/dog.jpg `
    data/raw/cat.jpg `
    data/raw/parrots.png `
    --top-k 5
```

The container uses a pinned Python base image, locked Linux dependencies and a non-root application user.

## Automated tests

After acquiring the required assets:

```powershell
python -m pytest tests/unit/test_inference.py -v
```

The inference test suite verifies model integrity, preprocessing, runtime contracts, real predictions, invalid input handling, corrupted artifact rejection and saved cross-platform prediction consistency.

The cross-platform test compares previously captured Windows and Docker execution evidence.

## Documentation

- [Formal proposal PDF](proposal/ResilientAI_Project_Proposal_V1.0.pdf)
- [Proposal LaTeX source](proposal/ResilientAI_Project_Proposal_V1.0.tex)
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
- [Phase 2 verification](docs/PHASE2_VERIFICATION.md)
- [Model manifest](models/model_manifest.json)
- [Workload manifest](data/workload_manifest.json)

## Limitations

- Experiments currently use one physical host.
- The planned coordinator and broker are centralized.
- Worker failure recovery remains an implementation target.
- At most one accepted successful result is a design target, not exactly-once execution.
- Three sample images do not establish general model accuracy.
- Distributed throughput, communication overhead and fault recovery have not yet been measured.
- Third-party asset redistribution requires separate review.

Do not commit credentials or private academic materials to a public repository.
