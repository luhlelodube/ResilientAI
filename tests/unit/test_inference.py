
"""Automated inference correctness tests for ResilientAI."""

from __future__ import annotations

import io
import json
import shutil
from pathlib import Path

import numpy as np
import pytest
from PIL import Image, UnidentifiedImageError

from src.worker.inference import (
    DEFAULT_MANIFEST,
    DEFAULT_LABELS,
    LABELS_SHA256,
    MAX_IMAGE_BYTES,
    InferenceEngine,
    preprocess_image,
    sha256_file,
)


ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "data" / "raw"
RESULTS_DIR = ROOT / "results" / "phase2"

MANIFEST = json.loads(
    DEFAULT_MANIFEST.read_text(
        encoding="utf-8-sig"
    )
)

MODEL_PATH = (
    DEFAULT_MANIFEST.parent
    / MANIFEST["filename"]
)


@pytest.fixture(scope="session")
def engine():
    return InferenceEngine()


def make_image(
    mode="RGB",
    size=(320, 240),
):
    image = Image.new(mode, size)

    buffer = io.BytesIO()
    image.save(buffer, format="PNG")

    return buffer.getvalue()


# Model integrity


def test_model_exists():
    assert MODEL_PATH.is_file()


def test_model_file_size():
    assert (
        MODEL_PATH.stat().st_size
        == MANIFEST["size_bytes"]
    )


def test_model_sha256():
    assert (
        sha256_file(MODEL_PATH)
        == MANIFEST["sha256"]
    )


def test_label_count():
    labels = DEFAULT_LABELS.read_text(
        encoding="utf-8-sig"
    ).splitlines()

    assert len(labels) == 1000


def test_label_sha256():
    assert (
        sha256_file(DEFAULT_LABELS)
        == LABELS_SHA256
    )


# Runtime interface


def test_cpu_execution_provider(engine):
    assert engine.session.get_providers() == [
        "CPUExecutionProvider"
    ]


def test_input_contract(engine):
    inputs = engine.session.get_inputs()

    assert len(inputs) == 1
    assert inputs[0].name == "input"
    assert inputs[0].shape == [1, 3, 224, 224]
    assert inputs[0].type == "tensor(float)"


def test_output_contract(engine):
    outputs = engine.session.get_outputs()

    assert len(outputs) == 1
    assert outputs[0].name == "output"
    assert outputs[0].shape == [1, 1000]
    assert outputs[0].type == "tensor(float)"


# Image preprocessing


@pytest.mark.parametrize(
    "mode",
    ["RGB", "L", "RGBA"],
)
def test_image_modes(mode):
    tensor = preprocess_image(
        make_image(mode=mode)
    )

    assert tensor.shape == (1, 3, 224, 224)
    assert np.isfinite(tensor).all()


@pytest.mark.parametrize(
    "size",
    [(640, 480), (480, 640), (224, 224)],
)
def test_tensor_layout(size):
    tensor = preprocess_image(
        make_image(size=size)
    )

    assert tensor.shape == (1, 3, 224, 224)
    assert tensor.dtype == np.float32
    assert tensor.flags["C_CONTIGUOUS"]


def test_empty_image_rejected():
    with pytest.raises(
        ValueError,
        match="empty",
    ):
        preprocess_image(b"")


def test_invalid_image_rejected():
    with pytest.raises(UnidentifiedImageError):
        preprocess_image(b"not an image")


def test_oversized_payload_rejected():
    with pytest.raises(
        ValueError,
        match="payload limit",
    ):
        preprocess_image(
            b"x" * (MAX_IMAGE_BYTES + 1)
        )


def test_excessive_pixels_rejected(monkeypatch):
    payload = make_image(size=(320, 240))

    monkeypatch.setattr(
        "src.worker.inference.MAX_IMAGE_PIXELS",
        1000,
    )

    with pytest.raises(
        ValueError,
        match="pixel limit",
    ):
        preprocess_image(payload)


@pytest.mark.parametrize("size", [(10000, 1), (1, 10000)])
def test_excessive_resize_rejected(size, monkeypatch):
    payload = make_image(size=size)
    def forbidden_resize(*args, **kwargs):
        pytest.fail("resize must not allocate an oversized image")
    monkeypatch.setattr(Image.Image, "resize", forbidden_resize)
    with pytest.raises(ValueError, match="resized pixel limit"):
        preprocess_image(payload)


# Real image classification


@pytest.mark.parametrize(
    "filename,expected_class",
    [
        ("dog.jpg", "Samoyed"),
        ("cat.jpg", "Egyptian cat"),
        ("parrots.png", "macaw"),
    ],
)
def test_real_image_classification(
    engine,
    filename,
    expected_class,
):
    result = engine.predict_file(
        RAW_DIR / filename
    )

    assert (
        result["predictions"][0]["label"]
        == expected_class
    )


@pytest.mark.parametrize(
    "filename",
    ["dog.jpg", "cat.jpg", "parrots.png"],
)
def test_probability_normalization(
    engine,
    filename,
):
    result = engine.predict_file(
        RAW_DIR / filename,
        top_k=1000,
    )

    probabilities = [
        prediction["probability"]
        for prediction in result["predictions"]
    ]

    assert len(probabilities) == 1000
    assert all(
        0 <= value <= 1
        for value in probabilities
    )

    assert np.isclose(
        sum(probabilities),
        1.0,
        atol=1e-5,
    )


def test_prediction_ordering(engine):
    result = engine.predict_file(
        RAW_DIR / "dog.jpg",
        top_k=10,
    )

    predictions = result["predictions"]

    probabilities = [
        prediction["probability"]
        for prediction in predictions
    ]

    assert probabilities == sorted(
        probabilities,
        reverse=True,
    )

    assert [
        p["rank"] for p in predictions
    ] == list(range(1, 11))

    assert len({
        p["class_id"] for p in predictions
    }) == 10


@pytest.mark.parametrize(
    "top_k",
    [1, 5, 10, 100, 1000],
)
def test_valid_top_k(engine, top_k):
    result = engine.predict_file(
        RAW_DIR / "cat.jpg",
        top_k=top_k,
    )

    assert len(result["predictions"]) == top_k


@pytest.mark.parametrize(
    "top_k",
    [0, -1, 1001, 2.5, "5", True, None],
)
def test_invalid_top_k(engine, top_k):
    with pytest.raises(ValueError):
        engine.predict_file(
            RAW_DIR / "dog.jpg",
            top_k=top_k,
        )


# Consistency and serialization


def test_repeatable_predictions(engine):
    image_path = RAW_DIR / "dog.jpg"

    first = engine.predict_file(image_path)
    second = engine.predict_file(image_path)

    assert (
        first["predictions"]
        == second["predictions"]
    )


def test_file_and_bytes_consistency(engine):
    image_path = RAW_DIR / "cat.jpg"

    file_result = engine.predict_file(image_path)

    bytes_result = engine.predict_bytes(
        image_path.read_bytes()
    )

    assert (
        file_result["predictions"]
        == bytes_result["predictions"]
    )

    assert (
        file_result["input_sha256"]
        == bytes_result["input_sha256"]
    )


def test_json_serialization(engine):
    result = engine.predict_file(
        RAW_DIR / "dog.jpg"
    )

    encoded = json.dumps(
        result,
        allow_nan=False,
    )

    decoded = json.loads(encoded)

    assert decoded == result


def test_timing_measurements(engine):
    result = engine.predict_file(
        RAW_DIR / "cat.jpg"
    )

    timings = result["timing_ms"]

    assert all(
        np.isfinite(value) and value >= 0
        for value in timings.values()
    )

    component_sum = (
        timings["preprocessing"]
        + timings["inference"]
        + timings["postprocessing"]
    )

    assert timings["total"] + 1e-6 >= component_sum


# Integrity failure handling


def test_corrupted_model_rejected(tmp_path):
    manifest_path = (
        tmp_path / "model_manifest.json"
    )

    shutil.copyfile(
        DEFAULT_MANIFEST,
        manifest_path,
    )

    corrupted_model = (
        tmp_path / MANIFEST["filename"]
    )

    shutil.copyfile(
        MODEL_PATH,
        corrupted_model,
    )

    # Modify one byte without changing file size.
    with corrupted_model.open("r+b") as stream:
        original = stream.read(1)

        stream.seek(0)

        stream.write(
            bytes([original[0] ^ 0xFF])
        )

    with pytest.raises(
        ValueError,
        match="SHA-256 mismatch",
    ):
        InferenceEngine(
            manifest_path=manifest_path,
            labels_path=DEFAULT_LABELS,
        )


def test_corrupted_labels_rejected(tmp_path):
    corrupted_labels = (
        tmp_path / "imagenet_classes.txt"
    )

    corrupted_labels.write_bytes(
        DEFAULT_LABELS.read_bytes()
        + b"\ncorrupted"
    )

    with pytest.raises(
        ValueError,
        match="label SHA-256 mismatch",
    ):
        InferenceEngine(
            manifest_path=DEFAULT_MANIFEST,
            labels_path=corrupted_labels,
        )


# Cross-platform regression evidence


def test_windows_docker_consistency():
    windows = json.loads(
        (
            RESULTS_DIR
            / "initial_predictions.json"
        ).read_text(encoding="utf-8-sig")
    )

    docker = json.loads(
        (
            RESULTS_DIR
            / "docker_predictions.json"
        ).read_text(encoding="utf-8-sig")
    )

    assert (
        len(windows["results"])
        == len(docker["results"])
        == 3
    )

    for native, container in zip(
        windows["results"],
        docker["results"],
    ):
        assert native["image"] == container["image"]

        assert (
            native["model_sha256"]
            == container["model_sha256"]
        )

        assert (
            native["input_sha256"]
            == container["input_sha256"]
        )

        assert [
            p["class_id"]
            for p in native["predictions"]
        ] == [
            p["class_id"]
            for p in container["predictions"]
        ]

        assert [
            p["label"]
            for p in native["predictions"]
        ] == [
            p["label"]
            for p in container["predictions"]
        ]

        np.testing.assert_allclose(
            [
                p["probability"]
                for p in native["predictions"]
            ],
            [
                p["probability"]
                for p in container["predictions"]
            ],
            rtol=1e-6,
            atol=1e-7,
        )
