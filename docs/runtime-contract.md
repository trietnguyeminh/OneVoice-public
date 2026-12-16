# Local inference distribution contract

Status: planned interface; no production bundle has been published yet.

The public launcher requires Python 3.11+ and a separately supplied, trusted platform-specific runtime bundle. The bundle is built from the same frozen engine as the private edition; it must not contain source notebooks, training data, credentials or private evaluation sets.

The bundle must include manifest.json with schema_version: 1, entrypoint (relative executable path), model_manifest (relative model configuration path), and files (relative file paths mapped to SHA-256 hashes). Include all executable dependencies, model weights and tokenizer assets in the integrity manifest. Obtain the manifest through a trusted release channel; hashes alone do not authenticate the publisher.

Example invocation after a compatible runtime is available:

    python infer.py --bundle runtime --direction vi_en --input input.wav --output translated.wav

The executable accepts --direction vi_en/en_vi, --input, --output and --models. It writes a WAV only for accepted output; flagged turns should return a nonzero status without speaking an unsafe result. Diagnostic JSON is written to stdout. No cloud fallback is permitted. Network isolation must be tested separately; offline environment flags alone do not enforce network isolation.

Acceptance requires matching model hashes, settings, transcripts, translations and safety decisions on identical inputs and the same target platform. Verify audio output, latency and offline behavior independently. Public package parity is not yet measured.
