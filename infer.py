"""Launch a trusted local OneVoice inference bundle; no model fallback."""
import argparse
import json
import math
import os
from pathlib import Path
import subprocess
import tempfile
import wave

from bundle import digest, verify_bundle


def valid_wav(path):
    with wave.open(str(path), "rb") as audio:
        if audio.getnchannels() < 1 or audio.getframerate() <= 0 or audio.getnframes() <= 0:
            raise ValueError("Empty or invalid output WAV")
        frames = audio.readframes(audio.getnframes())
        if len(frames) != audio.getnframes() * audio.getnchannels() * audio.getsampwidth():
            raise ValueError("Truncated output WAV")


def run(args):
    root = args.bundle.resolve(strict=True)
    exe, models, metadata = verify_bundle(root, args.manifest_sha256)
    if args.check:
        print(json.dumps({"status": "VERIFIED", **metadata}, ensure_ascii=False))
        return 0
    audio = args.input.resolve(strict=True)
    if not audio.is_file():
        raise ValueError("Input must be an audio file")
    if args.output.is_symlink():
        raise ValueError("Output cannot be a symlink")
    out = args.output.resolve()
    if out == audio or out.exists() or out.is_relative_to(root):
        raise ValueError("Output must be a new path outside the bundle")
    if out.suffix.lower() != ".wav":
        raise ValueError("Output must have a .wav extension")
    out.parent.mkdir(parents=True, exist_ok=True)
    metadata["input_sha256"] = digest(audio)
    env = dict(os.environ, HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1",
               HF_DATASETS_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1")
    with tempfile.TemporaryDirectory(prefix=".onevoice-", dir=out.parent) as temp:
        staged = Path(temp) / "output.wav"
        result = subprocess.run(
            [str(exe), "--direction", args.direction, "--input", str(audio),
             "--output", str(staged), "--models", str(models)],
            cwd=root, env=env, capture_output=True, text=True, encoding="utf-8",
            timeout=args.timeout,
        )
        try:
            report = json.loads(result.stdout)
        except ValueError as exc:
            raise ValueError("Runtime did not return a diagnostic JSON object") from exc
        if not isinstance(report, dict) or report.get("release_id") != metadata["release_id"] or report.get("direction") != args.direction:
            raise ValueError("Runtime diagnostic release/direction mismatch")
        if not all(isinstance(report.get(key), str) for key in ("source_text", "translation")):
            raise ValueError("Missing transcript/translation")
        status = report.get("status")
        if status == "FLAG" and result.returncode == 3:
            print(json.dumps({**report, **metadata}, ensure_ascii=False))
            return 3
        if status != "COMMIT" or result.returncode != 0:
            raise ValueError("Runtime failed or returned inconsistent status")
        if not report["source_text"].strip() or not report["translation"].strip():
            raise ValueError("Empty committed text")
        if staged.is_symlink() or not staged.is_file():
            raise ValueError("Runtime did not produce a regular WAV")
        valid_wav(staged)
        # Atomic, no-overwrite publication on the same filesystem.
        metadata["output_sha256"] = digest(staged)
        os.link(staged, out)
    print(json.dumps({**report, **metadata}, ensure_ascii=False))
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--manifest-sha256", help="Trusted SHA-256 of manifest.json")
    parser.add_argument("--check", action="store_true", help="Verify only; do not run inference")
    parser.add_argument("--direction", choices=("vi_en", "en_vi"))
    parser.add_argument("--input", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--timeout", type=float, default=120.0)
    args = parser.parse_args(argv)
    if not args.check and not all((args.direction, args.input, args.output)):
        parser.error("--direction, --input and --output are required for inference")
    if not math.isfinite(args.timeout) or args.timeout <= 0:
        parser.error("--timeout must be positive")
    try:
        return run(args)
    except (OSError, ValueError, KeyError, TypeError, RuntimeError, EOFError,
            wave.Error, subprocess.TimeoutExpired) as exc:
        parser.exit(2, f"OneVoice unavailable or invalid: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
