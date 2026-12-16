# OneVoice — Offline Speech Translation (Inference Edition)

Vietnamese–English bidirectional speech translation, designed for local, safety-aware inference. This repository contains the distribution interface and verification tools, not the training or research source.

**Release status: inference launcher available; production model/runtime bundle not published.** The launcher alone cannot recognize, translate or synthesize speech. No substitute model or cloud fallback is used.

## System components

| Component | Role |
|---|---|
| Audio frontend | Audio input and preparation |
| ASR (Automatic Speech Recognition) | Speech to source text |
| MT (Machine Translation) | Vietnamese ↔ English translation |
| Semantic verification | Preserve critical information; return COMMIT or FLAG |
| TTS (Text-to-Speech) | Accepted translation to local audio |
| Edge runtime | Compiled local engine and model execution |
| Evaluation | Integrity, report comparison and release acceptance |

The public file-mode interface accepts an audio file, an explicit translation direction and an output WAV path. Live microphone/streaming interaction, target-device acceleration and full performance parity are not established by this interface.

## Install and run

Requires Python 3.11+ (standard library only for the launcher) and a trusted, platform-specific OneVoice bundle containing the executable, model assets and versioned manifest. No production bundle is linked here yet.

```bash
git clone https://github.com/trietnguyeminh/OneVoice-public.git
cd OneVoice-public
python infer.py --bundle runtime --check
python infer.py --bundle runtime --direction vi_en --input input.wav --output translated.wav
python infer.py --bundle runtime --direction en_vi --input english.wav --output vietnamese.wav
```

Obtain the manifest SHA-256 through a trusted release channel and supply `--manifest-sha256 HASH` to check the expected value. Local file integrity checks alone do not authenticate the publisher. Run only trusted executables.

The launcher checks the bundle and required model files before running. It returns JSON diagnostics. Accepted results produce a WAV at a new output path; flagged turns do not publish an audio file. Exit codes: 0 accepted or verified, 3 flagged, 2 invalid or unavailable.

## Verify and compare

```bash
python -m unittest discover -s tests -v
python tools/compare_reports.py --private private.json --public public.json
```

The tests use synthetic fixtures and mocked runtime responses; they do not measure speech recognition or translation quality. The comparison checks input and model fingerprints, text and decision, and separately reports identical audio bytes. Offline behavior, latency, memory, audio quality and target hardware must be independently tested.

## Distribution boundary

| Public distribution | Not included |
|---|---|
| Launcher, documentation, tests and diagnostic comparison | Training notebooks, datasets, private benchmark sets |
| Approved compiled runtime and model assets (pending release) | Proprietary algorithm source, logs, credentials and private research history |

Same frozen models and execution behavior are the intended parity target. No claim of measured parity, device validation, real-time speed or NPU acceleration is made. Compiled code and model weights can be reverse engineered. Redistribution rights must be checked before publishing binaries or weights.

- [Runtime contract](docs/runtime-contract.md)
- [Release acceptance checklist](docs/release-checklist.md)
