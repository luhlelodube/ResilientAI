# Verified environment - December 10, 2026

Razer Blade 14 (2022), Ryzen 9 6900HX, 8 physical cores/16 logical processors, 16 GB installed RAM (15.26 GiB usable), RTX 3080 Ti Laptop GPU (16384 MiB VRAM), Windows 11 Home x64 build 26300, 376.49 GiB free at inspection. NVIDIA driver 616.92; reported CUDA compatibility 13.4, not a verified CUDA toolkit.

Host Python 3.12.10, pip 25.0.1, Git 2.52.0.windows.1, VS Code 1.150.0. WSL 2.6.1.0, Ubuntu and docker-desktop WSL2 running. Docker Desktop 4.52.0, Engine 29.0.1, Compose 2.40.3-desktop.1, desktop-linux context, overlayfs, x86_64, 16 logical CPUs, 7.39 GiB memory.

## Observed smoke tests

- `docker run --rm hello-world`: successful image pull and execution.
- `docker run --rm python:3.12-slim python --version`: Python 3.12.16.
- Python container imports platform, sqlite3 and xmlrpc.client: PASS. SQLite 3.46.1; kernel 6.6.87.2-microsoft-standard-WSL2; glibc 2.41.
- Python image reported digest: `sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016`.
- Created resilientai-test-network, started Python HTTP server in independent container and executed client container using service hostname: HTTP 200, PASS.
- Stopped temporary server and removed test network. Nine previous containers remained stopped.

## Phase 1 final verification

Host ports 8000, 8080, 9000, 5672 and 15672 were checked before and after Docker startup. No listeners were observed during the environment checks.

The initial Git baseline was committed as `6d49f85` and synchronized with origin/main.

## Phase 2 environment - December 11, 2026

Host virtual environment:

- Python 3.12.10.
- pip 26.3.1.
- ONNX Runtime 1.32.0.
- ONNX 1.23.2.
- NumPy 2.5.5.
- Pillow 13.0.0.
- Pytest 9.2.0.
- psutil 7.2.2.

Windows dependency consistency and CPUExecutionProvider availability verified.

Exact Windows and Linux dependency versions are recorded in requirements-windows.lock.txt and requirements-linux.lock.txt.

## Verified Linux inference container

- Docker Desktop 4.52.0.
- Docker Engine 29.0.1.
- Linux amd64 architecture.
- 16 available logical processors.
- Docker memory allocation: 7933726720 bytes.
- Inference test CPU quota: 1 CPU.
- Inference test memory limit: 512 MiB.
- Application UID and GID: 10001.
- Read-only model and workload mounts.
- Network disabled during inference verification.

Pinned Python base image digest:

`sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016`

Final verified Phase 2 inference image ID:

`sha256:42765a59429b70da31e28057488b90f3226574e409833551a343da8107cf9d4d`

Reported image size: 115756935 bytes.

## Verification results

Real model inference passed on Windows and Linux Docker.

All 44 Windows automated regression tests passed, including comparison against saved Linux prediction evidence.

A non-fatal ONNX Runtime telemetry identifier persistence warning occurred during Linux execution. Inference remained successful.

At Phase 2, GPU container execution and RabbitMQ integration were not yet verified. RabbitMQ integration was subsequently verified; GPU execution remains outside scope.

Dependency version locking improves reproducibility but does not pin individual package artifact hashes.

## Final environment - December 15, 2026

Distributed direct dependencies: FastAPI 0.115.12, Uvicorn 0.34.2, Pika 1.3.2, HTTPX 0.28.1. RabbitMQ 4.4.1-management, Erlang 29.2. Host analysis Matplotlib 3.11.2. Core inference dependencies locked; distributed transitive dependencies are not fully locked. Final pip check and 65 unit tests passed. Docker V2.1 manifest list digest `sha256:450cd2e7ed713f7b5c69703acaaef7bf87c26ee564d072f47077045c9d981630`; historical image tag phase3 retained. Coordinator/worker default 1 CPU and 512 MiB each, broker 1 CPU and 1 GiB. Final sampled coordinator memory 64.37 MiB after recreation and smoke; not peak usage. Telemetry warning nonfatal in tested runs.
