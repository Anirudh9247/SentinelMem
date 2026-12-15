"""Prepare the pinned Qwen snapshot for offline loading without copying weights."""

import argparse
import hashlib
import os
from pathlib import Path
import shutil

WEIGHTS_SHA256 = "f47f71177f32bcd101b7573ec9171e6a57f4f4d31148d38e382306f42996874b"
SMALL_FILES = (
    "config.json", "generation_config.json", "tokenizer.json", "tokenizer_config.json",
    "merges.txt", "vocab.json", "LICENSE",
)
DESTINATION = Path(__file__).resolve().parents[1] / ".local" / "models" / "qwen3-0.6b"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    args = parser.parse_args()
    source = args.source.resolve()
    weights = [path for path in source.glob("model*.safetensors") if path.is_file()]
    if len(weights) != 1:
        raise SystemExit("Expected exactly one model*.safetensors file in the source folder.")
    for name in SMALL_FILES:
        if not (source / name).is_file():
            raise SystemExit(f"Missing required file: {name}")
    digest = sha256(weights[0])
    if digest != WEIGHTS_SHA256:
        raise SystemExit(f"Weights SHA-256 mismatch: {digest}")
    DESTINATION.mkdir(parents=True, exist_ok=True)
    staged_weights = DESTINATION / "model.safetensors"
    if staged_weights.exists():
        if not os.path.samefile(weights[0], staged_weights):
            raise SystemExit(f"Refusing to replace existing weights: {staged_weights}")
    else:
        try:
            os.link(weights[0], staged_weights)
        except OSError as exc:
            raise SystemExit("Could not hard-link weights. Place the source on the same drive as the repo.") from exc
    for name in SMALL_FILES:
        shutil.copy2(source / name, DESTINATION / name)
    print(f"Weights SHA-256: {digest}")
    print(f"Offline model directory: {DESTINATION}")
    for name in SMALL_FILES:
        print(f"{name}: {sha256(DESTINATION / name)}")


if __name__ == "__main__":
    main()
