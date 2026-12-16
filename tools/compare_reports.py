"""Compare public/private inference reports from the same audio and hardware."""
import argparse
import json
import re
from pathlib import Path

FIELDS = ("release_id", "platform", "direction", "input_sha256", "model_fingerprint",
          "model_manifest_sha256", "source_text", "translation", "status")
HASH_FIELDS = ("input_sha256", "model_fingerprint", "model_manifest_sha256")


def compare(left, right):
    if not isinstance(left, dict) or not isinstance(right, dict):
        raise ValueError("Expected JSON objects")
    for report in (left, right):
        if not all(isinstance(report.get(key), str) for key in FIELDS):
            raise ValueError("Missing required diagnostic fields")
        if report["direction"] not in ("vi_en", "en_vi") or report["status"] not in ("COMMIT", "FLAG"):
            raise ValueError("Invalid direction or decision")
        if not all(re.fullmatch(r"[a-f0-9]{64}", report[key]) for key in HASH_FIELDS):
            raise ValueError("Invalid input or model fingerprint")
        if report["status"] == "COMMIT" and not re.fullmatch(r"[a-f0-9]{64}", str(report.get("output_sha256", ""))):
            raise ValueError("Missing committed audio SHA-256")
    differences = {field: {"private": left[field], "public": right[field]}
                   for field in FIELDS if left[field] != right[field]}
    return {"text_and_decision_match": not differences, "differences": differences,
            "audio_bytes_match": (left.get("output_sha256") == right.get("output_sha256")) if left["status"] == right["status"] == "COMMIT" else None,
            "scope": "Report and asset-fingerprint comparison only. Does not establish hardware, perceived speech quality, latency, or offline operation."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path, required=True)
    parser.add_argument("--public", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = compare(json.loads(args.private.read_text(encoding="utf-8")),
                         json.loads(args.public.read_text(encoding="utf-8")))
    except (OSError, ValueError) as exc:
        parser.exit(2, f"Invalid reports: {exc}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["text_and_decision_match"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
