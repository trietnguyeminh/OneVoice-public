"""Validate a locally provisioned inference bundle without executing it."""
import hashlib
import json
import platform
import re
from pathlib import Path, PurePosixPath

ROLES = {"asr_vi", "asr_en", "mt_vi_en", "mt_en_vi", "tts_vi", "tts_en"}
SHA256 = re.compile(r"[0-9a-fA-F]{64}\Z")


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def read_json(path):
    def unique(pairs):
        data = {}
        for key, value in pairs:
            if key in data:
                raise ValueError(f"Duplicate JSON key: {key}")
            data[key] = value
        return data
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)


def inside(root, relative):
    if not isinstance(relative, str) or not relative or "\\" in relative or ":" in relative:
        raise ValueError("Invalid bundle path")
    p = PurePosixPath(relative)
    if p.is_absolute() or any(x in ("", ".", "..") for x in relative.split("/")):
        raise ValueError(f"Invalid bundle path: {relative}")
    current = root
    for part in p.parts:
        current = current / part
        if current.is_symlink():
            raise ValueError(f"Symlink not permitted: {relative}")
    if not current.is_file() or not current.resolve().is_relative_to(root):
        raise ValueError(f"Missing or invalid bundle file: {relative}")
    return current


def platform_tag():
    return f"{platform.system().lower()}-{platform.machine().lower()}"


def verify_bundle(root, expected_manifest=None):
    root = Path(root).resolve(strict=True)
    manifest_path = inside(root, "manifest.json")
    manifest_hash = digest(manifest_path)
    if expected_manifest is not None and (
        not SHA256.fullmatch(expected_manifest) or manifest_hash != expected_manifest.lower()
    ):
        raise ValueError("Manifest SHA-256 mismatch")
    manifest = read_json(manifest_path)
    if not isinstance(manifest, dict) or manifest.get("schema_version") != 2:
        raise ValueError("Expected bundle schema 2")
    release = manifest.get("release_id")
    if not isinstance(release, str) or not release.strip():
        raise ValueError("Missing release_id")
    if manifest.get("platform") != platform_tag():
        raise ValueError(f"Bundle requires {manifest.get('platform')}; host is {platform_tag()}")
    files = manifest.get("files")
    if not isinstance(files, dict) or not files or "manifest.json" in files:
        raise ValueError("Invalid integrity manifest")
    folded = set()
    for name, expected in files.items():
        if name.casefold() in folded:
            raise ValueError(f"Case-colliding path: {name}")
        folded.add(name.casefold())
        if not isinstance(expected, str) or not SHA256.fullmatch(expected):
            raise ValueError(f"Invalid SHA-256: {name}")
        if digest(inside(root, name)) != expected.lower():
            raise ValueError(f"SHA-256 mismatch: {name}")
    actual = set()
    for path in root.rglob("*"):
        if path.is_symlink():
            raise ValueError(f"Unexpected symlink: {path}")
        if path.is_file():
            actual.add(path.relative_to(root).as_posix())
        elif not path.is_dir():
            raise ValueError(f"Unsupported file type: {path}")
    if actual != set(files) | {"manifest.json"}:
        raise ValueError("Bundle contains unlisted files")
    for field in ("entrypoint", "model_manifest"):
        if not isinstance(manifest.get(field), str) or manifest[field] not in files:
            raise ValueError(f"Unverified {field}")
    exe = inside(root, manifest["entrypoint"])
    models = inside(root, manifest["model_manifest"])
    model_data = read_json(models)
    if not isinstance(model_data, dict) or model_data.get("schema_version") != 1 or model_data.get("release_id") != release:
        raise ValueError("Model manifest version/release mismatch")
    assets = model_data.get("assets")
    if not isinstance(assets, dict) or not ROLES.issubset(assets):
        raise ValueError("Missing required model roles")
    seen = set()
    for role, paths in assets.items():
        if not isinstance(paths, list) or not paths:
            raise ValueError(f"Missing files for {role}")
        for name in paths:
            if not isinstance(name, str) or name not in files or name in seen or not name.startswith("models/"):
                raise ValueError(f"Invalid model asset: {name}")
            seen.add(name)
    if seen != {name for name in files if name.startswith("models/")}:
        raise ValueError("Unassigned model asset")
    fingerprint = hashlib.sha256(json.dumps({role: sorted((name, files[name].lower()) for name in paths) for role, paths in assets.items()}, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
    return exe, models, {"release_id": release, "platform": manifest["platform"],
                        "model_fingerprint": fingerprint, "model_manifest_sha256": digest(models),
                        "manifest_sha256": manifest_hash, "verified_files": len(files),
                        "trusted_hash_checked": expected_manifest is not None}
