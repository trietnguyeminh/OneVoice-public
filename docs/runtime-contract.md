# Local inference distribution contract

Status: schema 2 implemented in the launcher; no production bundle has been published. Schema 2 replaces the earlier planned schema 1 bundle format.

## Bundle layout

```text
runtime/
  manifest.json
  models.json
  runtime/onevoice-engine[.exe]
  models/asr_vi/...
  models/asr_en/...
  models/mt_vi_en/...
  models/mt_en_vi/...
  models/tts_vi/...
  models/tts_en/...
```

The outer runtime directory is the `--bundle` argument. The executable can be in a different relative location. All files (including native libraries) other than manifest.json must be listed by relative forward-slash path and SHA-256. Symlinks, traversal paths, case-colliding paths and unlisted files are rejected.

manifest.json fields:

- schema_version: integer 2
- release_id: nonempty release identifier
- platform: lower-case platform.system() + "-" + platform.machine(), e.g. windows-amd64
- entrypoint: relative path to executable
- model_manifest: relative path to models.json
- files: map of relative file paths to SHA-256 hex strings

models.json fields: schema_version (integer 1), release_id (same value), assets (map of role to nonempty list of model file paths). Required roles are asr_vi, asr_en, mt_vi_en, mt_en_vi, tts_vi, tts_en. Each path must be listed in files and begin with models/. Each model file must belong to exactly one role. Additional role names are allowed.

## Execution

The executable accepts --direction vi_en/en_vi, --input, --output and --models. The models path is the verified models.json. It emits one JSON object to stdout, with release_id, direction, source_text, translation and status (COMMIT or FLAG). Additional diagnostic fields may be included. A COMMIT returns exit 0 and writes a valid nonempty PCM WAV to the requested staging path. A FLAG returns exit 3; no output audio is published. Other statuses or invalid diagnostics are rejected by the launcher (exit 2). Use stderr for runtime logs.

The launcher uses a temporary output path, validates WAV structure, and publishes only on successful COMMIT using an atomic no-overwrite hard link. The output filesystem must support hard links. It records SHA-256 of the input, output (when committed), manifest, model manifest and canonical model file fingerprint in diagnostics.

Model provisioning can occur before inference, but execution must not depend on network access. Offline environment flags are set; they do not sandbox arbitrary executables. Use a trusted bundle and separately verify network isolation.

This interface is for file-based inference only. Microphone, preview streaming and hardware-specific acceleration are separate validation tasks. No benchmark result is implied by satisfying the interface.
