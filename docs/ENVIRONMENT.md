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

Resource budgets and exact runtime dependency pins remain pending. No GPU container test, RabbitMQ test or actual model execution performed. Host ports require recheck after Docker startup.
