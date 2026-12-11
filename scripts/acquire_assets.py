
"""Acquire and verify ResilientAI third-party assets."""

from __future__ import annotations

import hashlib
import json
import os
import tempfile
import urllib.request
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

MODEL_DIR = ROOT / "models"
DATA_DIR = ROOT / "data" / "raw"


def read_json(path: Path) -> dict:
    return json.loads(
        path.read_text(encoding="utf-8-sig")
    )


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()

    with path.open("rb") as stream:
        for chunk in iter(
            lambda: stream.read(1024 * 1024),
            b"",
        ):
            digest.update(chunk)

    return digest.hexdigest()


def verify_asset(
    path: Path,
    expected_hash: str,
    expected_size: int | None = None,
) -> bool:

    if not path.is_file():
        return False

    if expected_size is not None:
        if path.stat().st_size != expected_size:
            return False

    return (
        sha256_file(path).lower()
        == expected_hash.lower()
    )


def acquire_asset(
    url: str,
    destination: Path,
    expected_hash: str,
    expected_size: int | None = None,
) -> None:

    destination.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    if verify_asset(
        destination,
        expected_hash,
        expected_size,
    ):
        print(f"[VERIFIED] {destination.name}")
        return

    print(f"[DOWNLOAD] {destination.name}")

    temporary_path = None

    try:
        with tempfile.NamedTemporaryFile(
            dir=destination.parent,
            suffix=".download",
            delete=False,
        ) as temporary:

            temporary_path = Path(
                temporary.name
            )

            request = urllib.request.Request(
                url,
                headers={
                    "User-Agent": (
                        "ResilientAI-AssetAcquisition/1.0"
                    )
                },
            )

            with urllib.request.urlopen(
                request,
                timeout=60,
            ) as response:

                downloaded = 0

                size_limit = (
                    expected_size
                    if expected_size is not None
                    else 1024 * 1024
                )

                while True:
                    chunk = response.read(
                        1024 * 1024
                    )

                    if not chunk:
                        break

                    downloaded += len(chunk)

                    if downloaded > size_limit:
                        raise ValueError(
                            "Download exceeds expected size."
                        )

                    temporary.write(chunk)

        if not verify_asset(
            temporary_path,
            expected_hash,
            expected_size,
        ):
            raise ValueError(
                f"Integrity verification failed: "
                f"{destination.name}"
            )

        os.replace(
            temporary_path,
            destination,
        )

        print(f"[PASS] {destination.name}")

    finally:
        if temporary_path is not None:
            temporary_path.unlink(
                missing_ok=True
            )


def main() -> None:

    model = read_json(
        MODEL_DIR / "model_manifest.json"
    )

    workload = read_json(
        ROOT / "data" / "workload_manifest.json"
    )

    acquire_asset(
        url=model["source_url"],
        destination=MODEL_DIR / model["filename"],
        expected_hash=model["sha256"],
        expected_size=model["size_bytes"],
    )

    labels = model["labels"]

    acquire_asset(
        url=labels["source_url"],
        destination=MODEL_DIR / labels["filename"],
        expected_hash=labels["sha256"],
    )

    for image in workload["images"]:

        acquire_asset(
            url=image["source_url"],
            destination=DATA_DIR / image["filename"],
            expected_hash=image["sha256"],
            expected_size=image["size_bytes"],
        )

    print()
    print("All five required assets verified.")
    print("Asset acquisition: PASS")


if __name__ == "__main__":
    main()
