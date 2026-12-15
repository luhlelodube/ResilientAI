
"""Reusable CPU inference engine for ResilientAI."""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import time
from pathlib import Path

import numpy as np
import onnxruntime as ort
from PIL import Image, ImageOps


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DEFAULT_MANIFEST = (
    PROJECT_ROOT / "models" / "model_manifest.json"
)

DEFAULT_LABELS = (
    PROJECT_ROOT / "models" / "imagenet_classes.txt"
)

LABELS_SHA256 = (
    "1f386e0d1cb6e28b9c2dac651c3dea680"
    "1e98ad1b41a14ce6bb1a093d72069f5"
)

IMAGE_SIZE = 224
RESIZE_SIZE = 256

MAX_IMAGE_BYTES = 20 * 1024 * 1024
MAX_IMAGE_PIXELS = 20_000_000
MAX_RESIZED_PIXELS = 20_000_000

MEAN = np.array(
    [0.485, 0.456, 0.406],
    dtype=np.float32,
)

STD = np.array(
    [0.229, 0.224, 0.225],
    dtype=np.float32,
)


def sha256_file(path: Path) -> str:
    """Calculate the SHA-256 fingerprint of a file."""

    digest = hashlib.sha256()

    with path.open("rb") as stream:
        for chunk in iter(
            lambda: stream.read(1024 * 1024),
            b"",
        ):
            digest.update(chunk)

    return digest.hexdigest()


def preprocess_image(image_bytes: bytes) -> np.ndarray:
    """Convert encoded image bytes into an NCHW tensor."""

    if not image_bytes:
        raise ValueError("Image payload is empty.")

    if len(image_bytes) > MAX_IMAGE_BYTES:
        raise ValueError("Image exceeds the payload limit.")

    with Image.open(io.BytesIO(image_bytes)) as image:
        width, height = image.size

        if width * height > MAX_IMAGE_PIXELS:
            raise ValueError("Image exceeds the pixel limit.")

        image = ImageOps.exif_transpose(image)
        width, height = image.size

        if width <= height:
            new_width = RESIZE_SIZE
            new_height = int(height * RESIZE_SIZE / width)
        else:
            new_height = RESIZE_SIZE
            new_width = int(width * RESIZE_SIZE / height)

        if new_width * new_height > MAX_RESIZED_PIXELS:
            raise ValueError("Image exceeds the resized pixel limit.")

        image = image.convert("RGB")
        image = image.resize(
            (new_width, new_height),
            Image.Resampling.BICUBIC,
        )

        left = (new_width - IMAGE_SIZE) // 2
        top = (new_height - IMAGE_SIZE) // 2

        image = image.crop(
            (
                left,
                top,
                left + IMAGE_SIZE,
                top + IMAGE_SIZE,
            )
        )

        array = np.asarray(
            image,
            dtype=np.float32,
        )

    array /= np.float32(255.0)
    array = (array - MEAN) / STD

    tensor = array.transpose(2, 0, 1)
    tensor = np.expand_dims(tensor, axis=0)

    return np.ascontiguousarray(
        tensor,
        dtype=np.float32,
    )


class InferenceEngine:
    """Load one verified model and reuse its inference session."""

    def __init__(
        self,
        manifest_path: Path = DEFAULT_MANIFEST,
        labels_path: Path = DEFAULT_LABELS,
    ) -> None:

        initialization_start = time.perf_counter()

        manifest_path = Path(manifest_path)
        labels_path = Path(labels_path)

        self.manifest = json.loads(
            manifest_path.read_text(
                encoding="utf-8-sig",
            )
        )

        self.model_path = (
            manifest_path.parent
            / self.manifest["filename"]
        )

        self.model_id = self.manifest["model_id"]
        self.model_version = self.manifest["version"]

        self._verify_model()

        if sha256_file(labels_path) != LABELS_SHA256:
            raise ValueError(
                "Classification label SHA-256 mismatch."
            )

        self.labels = labels_path.read_text(
            encoding="utf-8-sig",
        ).splitlines()

        if len(self.labels) != 1000:
            raise ValueError(
                "Expected exactly 1000 classification labels."
            )

        options = ort.SessionOptions()

        options.intra_op_num_threads = 1
        options.inter_op_num_threads = 1

        options.execution_mode = (
            ort.ExecutionMode.ORT_SEQUENTIAL
        )

        options.graph_optimization_level = (
            ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        )

        self.session = ort.InferenceSession(
            str(self.model_path),
            sess_options=options,
            providers=["CPUExecutionProvider"],
        )

        self.input_name = self.manifest["input"]["name"]
        self.output_name = self.manifest["output"]["name"]

        self._verify_tensor_contract()

        self.initialization_ms = (
            time.perf_counter() - initialization_start
        ) * 1000.0

    def _verify_model(self) -> None:
        """Check model existence, size and fingerprint."""

        if not self.model_path.is_file():
            raise FileNotFoundError(
                f"Model not found: {self.model_path}"
            )

        if (
            self.model_path.stat().st_size
            != self.manifest["size_bytes"]
        ):
            raise ValueError("Model file size mismatch.")

        actual_hash = sha256_file(self.model_path)

        if actual_hash != self.manifest["sha256"]:
            raise ValueError("Model SHA-256 mismatch.")

    def _verify_tensor_contract(self) -> None:
        """Confirm the runtime matches the expected interface."""

        inputs = self.session.get_inputs()
        outputs = self.session.get_outputs()

        if len(inputs) != 1 or len(outputs) != 1:
            raise ValueError("Unexpected model interface.")

        if inputs[0].name != self.input_name:
            raise ValueError("Unexpected model input name.")

        if outputs[0].name != self.output_name:
            raise ValueError("Unexpected model output name.")

        if inputs[0].shape != [1, 3, 224, 224]:
            raise ValueError("Unexpected model input shape.")

        if outputs[0].shape != [1, 1000]:
            raise ValueError("Unexpected model output shape.")

        if (
            inputs[0].type != "tensor(float)"
            or outputs[0].type != "tensor(float)"
        ):
            raise ValueError("Unexpected tensor data type.")

    def predict_bytes(
        self,
        image_bytes: bytes,
        top_k: int = 5,
    ) -> dict:
        """Classify an encoded image and return a JSON-safe result."""

        if not isinstance(top_k, int) or isinstance(top_k, bool):
            raise ValueError("top_k must be an integer.")

        if not 1 <= top_k <= len(self.labels):
            raise ValueError("top_k is outside the valid range.")

        total_start = time.perf_counter()

        preprocessing_start = time.perf_counter()
        tensor = preprocess_image(image_bytes)

        preprocessing_ms = (
            time.perf_counter() - preprocessing_start
        ) * 1000.0

        inference_start = time.perf_counter()

        output = self.session.run(
            [self.output_name],
            {self.input_name: tensor},
        )[0]

        inference_ms = (
            time.perf_counter() - inference_start
        ) * 1000.0

        if output.shape != (1, 1000):
            raise RuntimeError("Unexpected prediction shape.")

        if not np.isfinite(output).all():
            raise RuntimeError("Non-finite prediction detected.")

        probabilities = output[0]

        if np.any(probabilities < 0):
            raise RuntimeError("Negative probability detected.")

        if not np.isclose(
            probabilities.sum(),
            1.0,
            atol=1e-5,
        ):
            raise RuntimeError(
                "Model probabilities do not sum to one."
            )

        postprocessing_start = time.perf_counter()

        # The verified model already contains Softmax.
        # Do not apply Softmax a second time.

        indices = np.argsort(
            -probabilities,
            kind="stable",
        )[:top_k]

        predictions = [
            {
                "rank": rank,
                "class_id": int(index),
                "label": self.labels[int(index)],
                "probability": float(probabilities[index]),
            }
            for rank, index in enumerate(indices, start=1)
        ]

        postprocessing_ms = (
            time.perf_counter() - postprocessing_start
        ) * 1000.0

        total_ms = (
            time.perf_counter() - total_start
        ) * 1000.0

        return {
            "model_id": self.model_id,
            "model_version": self.model_version,
            "model_sha256": self.manifest["sha256"],
            "provider": "CPUExecutionProvider",
            "input_sha256": hashlib.sha256(
                image_bytes
            ).hexdigest(),
            "input_size_bytes": len(image_bytes),
            "input_shape": list(tensor.shape),
            "probability_sum": float(
                probabilities.sum()
            ),
            "predictions": predictions,
            "timing_ms": {
                "preprocessing": preprocessing_ms,
                "inference": inference_ms,
                "postprocessing": postprocessing_ms,
                "total": total_ms,
            },
        }

    def predict_file(
        self,
        image_path: Path,
        top_k: int = 5,
    ) -> dict:
        """Classify an image stored on the filesystem."""

        image_path = Path(image_path)

        if image_path.stat().st_size > MAX_IMAGE_BYTES:
            raise ValueError("Image exceeds the payload limit.")

        result = self.predict_bytes(
            image_path.read_bytes(),
            top_k=top_k,
        )

        result["image"] = image_path.name

        return result


def main() -> None:
    parser = argparse.ArgumentParser(
        description="ResilientAI standalone image inference."
    )

    parser.add_argument(
        "images",
        nargs="+",
        type=Path,
        help="Input image paths.",
    )

    parser.add_argument(
        "--top-k",
        type=int,
        default=5,
    )

    args = parser.parse_args()

    engine = InferenceEngine()

    results = [
        engine.predict_file(
            image,
            top_k=args.top_k,
        )
        for image in args.images
    ]

    output = {
        "model_initialization_ms": (
            engine.initialization_ms
        ),
        "results": results,
    }

    print(
        json.dumps(
            output,
            indent=2,
            allow_nan=False,
        )
    )


if __name__ == "__main__":
    main()
