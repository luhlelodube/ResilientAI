
"""Benchmark standalone ResilientAI CPU inference."""

from __future__ import annotations

import argparse
import json
import platform
import time
from pathlib import Path

import numpy as np
import onnxruntime as ort
import psutil

from src.worker.inference import InferenceEngine


PROJECT_ROOT = Path(__file__).resolve().parents[1]

IMAGE_NAMES = (
    "dog.jpg",
    "cat.jpg",
    "parrots.png",
)

METRICS = (
    "preprocessing",
    "inference",
    "postprocessing",
    "total",
)


def summarize(values: list[float]) -> dict:
    """Calculate descriptive timing statistics."""

    array = np.asarray(values, dtype=np.float64)

    return {
        "count": len(values),
        "mean_ms": float(np.mean(array)),
        "median_ms": float(np.median(array)),
        "std_ms": float(np.std(array)),
        "min_ms": float(np.min(array)),
        "max_ms": float(np.max(array)),
        "p95_ms": float(np.percentile(array, 95)),
        "p99_ms": float(np.percentile(array, 99)),
    }


def run_benchmark(
    iterations: int,
    warmup: int,
) -> dict:
    """Run repeated sequential inference workloads."""

    if iterations < 1 or warmup < 0:
        raise ValueError("Invalid benchmark parameters.")

    engine = InferenceEngine()
    process = psutil.Process()

    images = {
        name: (
            PROJECT_ROOT / "data" / "raw" / name
        ).read_bytes()
        for name in IMAGE_NAMES
    }

    for _ in range(warmup):
        for image_bytes in images.values():
            engine.predict_bytes(image_bytes)

    records = []

    memory_before = process.memory_info().rss

    cpu_before = process.cpu_times()

    benchmark_start = time.perf_counter()

    for iteration in range(iterations):
        for name, image_bytes in images.items():

            result = engine.predict_bytes(image_bytes)

            records.append({
                "iteration": iteration + 1,
                "image": name,
                "input_size_bytes": len(image_bytes),
                "input_sha256": result["input_sha256"],
                "top_prediction": (
                    result["predictions"][0]["label"]
                ),
                "top_probability": (
                    result["predictions"][0]["probability"]
                ),
                "timing_ms": result["timing_ms"],
            })

    elapsed_seconds = (
        time.perf_counter() - benchmark_start
    )

    cpu_after = process.cpu_times()
    memory_after = process.memory_info().rss

    cpu_seconds = (
        cpu_after.user
        + cpu_after.system
        - cpu_before.user
        - cpu_before.system
    )

    overall = {
        metric: summarize([
            record["timing_ms"][metric]
            for record in records
        ])
        for metric in METRICS
    }

    per_image = {}

    for name in IMAGE_NAMES:
        selected = [
            record
            for record in records
            if record["image"] == name
        ]

        per_image[name] = {
            metric: summarize([
                record["timing_ms"][metric]
                for record in selected
            ])
            for metric in METRICS
        }

    return {
        "benchmark": "standalone_cpu_inference",
        "environment": {
            "platform": platform.platform(),
            "python_version": platform.python_version(),
            "onnxruntime_version": ort.__version__,
            "logical_cpus": psutil.cpu_count(),
            "physical_cores": psutil.cpu_count(
                logical=False
            ),
        },
        "configuration": {
            "model_id": engine.model_id,
            "model_sha256": engine.manifest["sha256"],
            "provider": "CPUExecutionProvider",
            "intra_op_threads": 1,
            "inter_op_threads": 1,
            "iterations_per_image": iterations,
            "warmup_iterations_per_image": warmup,
            "unique_images": len(images),
            "execution_mode": "sequential",
            "input_mode": "preloaded_bytes",
        },
        "model_initialization_ms": (
            engine.initialization_ms
        ),
        "total_requests": len(records),
        "elapsed_seconds": elapsed_seconds,
        "throughput_tasks_per_second": (
            len(records) / elapsed_seconds
        ),
        "resource_usage": {
            "rss_before_mib": (
                memory_before / 1024**2
            ),
            "rss_after_mib": (
                memory_after / 1024**2
            ),
            "process_cpu_seconds": cpu_seconds,
            "average_cpu_percent_one_core_scale": (
                cpu_seconds / elapsed_seconds * 100
            ),
        },
        "overall": overall,
        "per_image": per_image,
        "records": records,
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Benchmark ResilientAI CPU inference."
    )

    parser.add_argument(
        "--iterations",
        type=int,
        default=100,
    )

    parser.add_argument(
        "--warmup",
        type=int,
        default=10,
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=(
            PROJECT_ROOT
            / "results"
            / "phase2"
            / "cpu_benchmark.json"
        ),
    )

    args = parser.parse_args()

    result = run_benchmark(
        args.iterations,
        args.warmup,
    )

    args.output.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    args.output.write_text(
        json.dumps(
            result,
            indent=2,
            allow_nan=False,
        ),
        encoding="utf-8",
    )

    summary = {
        key: value
        for key, value in result.items()
        if key != "records"
    }

    print(json.dumps(summary, indent=2))
    print(f"\nBenchmark saved to: {args.output}")


if __name__ == "__main__":
    main()
