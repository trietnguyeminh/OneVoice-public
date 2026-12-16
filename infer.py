"""Launch a verified, locally installed OneVoice inference distribution."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess

def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def inside(root, relative):
    if not isinstance(relative, str) or Path(relative).is_absolute():
        raise ValueError("Bundle paths must be relative")
    p = (root / relative).resolve()
    if not p.is_relative_to(root) or not p.is_file():
        raise ValueError(f"Invalid or missing bundle file: {relative}")
    return p

def verify_bundle(root):
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    if manifest.get("schema_version") != 1:
        raise ValueError("Unsupported bundle schema")
    files = manifest["files"]
    if not isinstance(files, dict) or not files:
        raise ValueError("Empty integrity manifest")
    for name, expected in files.items():
        if digest(inside(root, name)) != expected.lower():
            raise ValueError(f"SHA-256 mismatch: {name}")
    for field in ("entrypoint", "model_manifest"):
        if manifest[field] not in files:
            raise ValueError(f"Unverified {field}")
    return inside(root, manifest["entrypoint"]), inside(root, manifest["model_manifest"])

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--direction", choices=("vi_en", "en_vi"), required=True)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        root = args.bundle.resolve()
        exe, models = verify_bundle(root)
        audio = args.input.resolve(strict=True)
        if not audio.is_file():
            raise ValueError("Input must be an audio file")
        out = args.output.resolve()
        if out == audio or out.exists():
            raise ValueError("Output must be a new path")
        if out.is_relative_to(root):
            raise ValueError("Output cannot overwrite the runtime bundle")
        out.parent.mkdir(parents=True, exist_ok=True)
        env = dict(os.environ, HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1",
                   HF_DATASETS_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1")
        result = subprocess.run([str(exe), "--direction", args.direction,
                                 "--input", str(audio), "--output", str(out),
                                 "--models", str(models)], cwd=root, env=env)
        return result.returncode
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(2, f"OneVoice runtime unavailable or invalid: {exc}\n")

if __name__ == "__main__":
    raise SystemExit(main())
