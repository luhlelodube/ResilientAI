
# Phase 2 - AI Model and Workload Verification

Verification date: December 11, 2026.

## 1. Objective

Establish a reproducible AI inference engine that can be deployed across independent distributed worker processes.

Phase 2 verifies actual neural network computation, model integrity, workload preparation, standalone performance, Linux container compatibility and automated regression correctness.

## 2. Model specification

| Property | Value |
|---|---|
| Architecture | MobileNetV3-Small-075 |
| Model version | 1.0.0 |
| Training dataset | ImageNet-1K |
| Format | ONNX |
| Precision | FP32 |
| Model size | 8192596 bytes |
| ONNX IR version | 6 |
| ONNX opset | 11 |
| Computational graph nodes | 196 |
| Input tensor | 1 x 3 x 224 x 224 |
| Output tensor | 1 x 1000 |
| Output activation | Softmax |
| Execution provider | CPUExecutionProvider |

Model SHA-256:

`9d3c03b8334c9de3a09c30ea03162e0c116e7c3e2af00aa9e73709d5888de85d`

The model source, published license, acquisition URL and verification details are recorded in `models/model_manifest.json`.

The classification label list contains 1000 categories and is independently verified using SHA-256.

## 3. Inference implementation

The reusable inference engine is implemented in:

`src/worker/inference.py`

Implemented capabilities:

- Model file size and SHA-256 verification.
- Classification label integrity verification.
- Persistent ONNX Runtime inference session.
- RGB, grayscale and RGBA image preprocessing.
- Bicubic resizing and center cropping.
- ImageNet normalization.
- Float32 NCHW tensor conversion.
- Input payload and image dimension limits.
- Top-k probability decoding.
- Deterministic prediction ordering.
- JSON-compatible prediction results.
- Separate preprocessing, inference and postprocessing timings.
- Monotonic task processing measurements.

The ONNX graph already contains Softmax. Additional Softmax processing is not applied.

The engine accepts encoded image bytes to support future distributed task payloads.

## 4. Functional classification verification

| Image | Top prediction | Class ID | Probability |
|---|---|---:|---:|
| dog.jpg | Samoyed | 258 | 0.4327517152 |
| cat.jpg | Egyptian cat | 285 | 0.3984843194 |
| parrots.png | macaw | 88 | 0.1375911087 |

All three image classification smoke tests passed.

The grayscale parrots image was successfully converted into the required RGB tensor representation.

Repeated Windows executions produced identical top-five prediction values.

These observations establish functional inference correctness for the selected samples, not general classification accuracy.

## 5. Standalone CPU benchmark

### 5.1 Experimental configuration

- Hardware: AMD Ryzen 9 6900HX.
- Physical CPU cores: 8.
- Logical CPU processors: 16.
- Operating system: Windows 11.
- Python: 3.12.10.
- ONNX Runtime: 1.32.0.
- Execution provider: CPUExecutionProvider.
- Intra-operation threads: 1.
- Inter-operation threads: 1.
- Unique input images: 3.
- Warm-up requests: 30.
- Measured requests: 300.
- Execution mode: sequential.
- Input mode: preloaded encoded image bytes.

### 5.2 Benchmark results

| Metric | Observed result |
|---|---:|
| Completed requests | 300 |
| Elapsed time | 5.6419565 seconds |
| Throughput | 53.1730 tasks/s |
| Model initialization | 33.7017 ms |
| Mean preprocessing | 15.7922 ms |
| Mean inference | 2.4461 ms |
| Mean postprocessing | 0.0965 ms |
| Mean total processing | 18.4599 ms |
| Median total processing | 12.6080 ms |
| P95 total processing | 39.5868 ms |
| P99 total processing | 41.5603 ms |
| Minimum total processing | 7.8602 ms |
| Maximum total processing | 45.6286 ms |

### 5.3 Per-image workload characteristics

| Image | Mean preprocessing | Mean inference | Mean total |
|---|---:|---:|---:|
| dog.jpg | 30.8317 ms | 2.4399 ms | 33.4824 ms |
| cat.jpg | 7.8559 ms | 2.4699 ms | 10.5554 ms |
| parrots.png | 8.6890 ms | 2.4285 ms | 11.3418 ms |

The dog image required approximately 3.17 times the total processing duration of the cat image.

Neural network execution duration remained similar across the three image workloads.

Preprocessing accounted for approximately 85.55 percent of mean total task processing time.

These findings support using complete task service duration rather than neural network inference duration alone when estimating worker load.

Workload-aware scheduling remains a potential enhancement requiring further controlled evaluation.

### 5.4 Resource measurements

| Metric | Observed result |
|---|---:|
| Starting process RSS | 76.7539 MiB |
| Ending process RSS | 77.4766 MiB |
| Process CPU time | 5.625 seconds |
| CPU utilization on one-core scale | 99.6995 percent |

RSS measurements represent starting and ending memory values rather than peak memory consumption.

The experiment does not establish the absence of memory leaks.

## 6. Docker verification

The inference engine was successfully built and executed in a Linux amd64 Docker container.

### 6.1 Runtime configuration

- Docker Desktop 4.52.0.
- Docker Engine 29.0.1.
- Pinned Python 3.12 slim base image.
- Locked Linux dependency versions.
- Non-root application user.
- UID and GID: 10001.
- CPU quota: 1 CPU.
- Memory limit: 512 MiB.
- Read-only model and workload mounts.
- Network disabled during inference.

Final verified image identifier:

`sha256:42765a59429b70da31e28057488b90f3226574e409833551a343da8107cf9d4d`

Reported image size: 115756935 bytes.

### 6.2 Cross-platform consistency

Windows and Linux Docker produced matching class identifiers, labels and top-five probability values for all three images.

Automated probability comparison used:

- Relative tolerance: 0.000001.
- Absolute tolerance: 0.0000001.

Cross-platform consistency: PASS.

A non-fatal ONNX Runtime telemetry identifier persistence warning occurred during Linux inference. Classification remained successful.

## 7. Automated regression verification

Test suite:

`tests/unit/test_inference.py`

| Test category | Passed |
|---|---:|
| Model and label integrity | 5 |
| Runtime and tensor contracts | 3 |
| Image preprocessing | 6 |
| Invalid image and payload rejection | 4 |
| Real image classification | 3 |
| Probability normalization | 3 |
| Prediction ordering | 1 |
| Valid top-k configurations | 5 |
| Invalid top-k rejection | 7 |
| Consistency, serialization and timing | 4 |
| Corrupted artifact rejection | 2 |
| Cross-platform consistency | 1 |
| Total | 44 |

Final observed regression run:

- Collected tests: 44.
- Passed tests: 44.
- Failed tests: 0.
- Skipped tests: 0.
- Execution duration: 0.865 seconds.

The suite runs on Windows and includes comparison against saved Linux Docker prediction evidence. It is not a complete Linux-native test execution.

## 8. Reproducibility

Reproducibility mechanisms include:

- Recorded model and workload source URLs.
- SHA-256 fingerprints for all five required assets.
- Separate Windows and Linux dependency locks.
- Pinned Docker base image digest.
- Explicit CPU execution provider and thread configuration.
- Reusable asset acquisition script.
- Individual benchmark request records.
- Machine-readable test reports.

All five existing assets passed integrity verification.

Independent downloading and verification of the classification label file also passed.

Fresh downloading of every asset through the acquisition script has not yet been independently tested.

Some asset URLs reference mutable upstream branches. Changed content is rejected by checksum validation.

Package artifact hashes are not yet pinned.

## 9. Evidence files

All recorded evidence is stored in `results/phase2/`:

- `initial_predictions.json`
- `cpu_benchmark.json`
- `docker_predictions.json`
- `docker_image_inspect.json`
- `inference_test_results.xml`
- `inference_test_output.txt`

The benchmark JSON includes all 300 measured request records.

## 10. Third-party assets

The ONNX model, downloaded classification labels and raw images are excluded from Git.

Their acquisition sources and fingerprints are documented in the model and workload manifests.

The model publisher declares an Apache-2.0 license. Redistribution conditions for all third-party assets require separate review before public distribution.

## 11. Limitations

- Only three unique images were evaluated.
- The benchmark used one physical host.
- The Windows benchmark was a single measured run.
- Distributed communication overhead was not measured.
- Distributed scheduling and fault recovery were not evaluated.
- GPU inference was not evaluated.
- Memory measurements do not establish peak memory usage.
- Exact preprocessing equivalence with the original export pipeline has not been established.

## 12. Conclusion

Phase 2 establishes a verified standalone AI inference component suitable for integration into the planned distributed execution framework.

The model executes successfully on Windows and Linux Docker, produces consistent predictions and passes all 44 automated regression tests.

The preliminary standalone CPU throughput is 53.17 tasks per second.

The next development phase introduces the coordinator, RabbitMQ messaging and independent worker execution.

Technical verification status: PASS.

## 13. Final repository preparation

The final Docker build was verified after excluding downloaded
classification labels from the build context.

Personal filesystem paths and the test machine hostname were
sanitized in the committed regression evidence. Test outcomes
and measured performance values were preserved.
