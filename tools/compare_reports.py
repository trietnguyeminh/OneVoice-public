"""Compare public/private inference reports from the same audio and hardware."""
import argparse
import json
from pathlib import Path

FIELDS = ("release_id", "platform", "direction", "source_text", "translation", "status")


def compare(left, right):
    if not isinstance(left, dict) or not isinstance(right, dict):
        raise ValueError("Expected JSON objects")
    for report in (left, right):
        if not all(isinstance(report.get(key), str) for key in FIELDS):
            raise ValueError("Missing required diagnostic fields")
        if report["direction"] not in ("vi_en", "en_vi") or report["status"] not in ("COMMIT", "FLAG"):
            raise ValueError("Invalid direction or decision")
    differences = {field: {"private": left[field], "public": right[field]}
                   for field in FIELDS if left[field] != right[field]}
    return {"text_and_decision_match": not differences, "differences": differences,
            "scope": "Report comparison only. Does not establish model identity, audio parity, latency, or offline operation."}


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
