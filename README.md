# OneVoice — Offline Speech Translation (Inference Edition)

OneVoice is a Vietnamese–English bidirectional, safety-aware speech translation research project. This repository is intended for distribution and use of the inference runtime, not for training or reproduction of the research process.

## System components

| Component | Role |
|---|---|
| Audio frontend | Audio capture and preparation |
| ASR (Automatic Speech Recognition) | Speech to source text |
| MT (Machine Translation) | Vietnamese ↔ English translation |
| Semantic verification | Check critical information and flag unsafe output |
| TTS (Text-to-Speech) | Synthesize target-language speech |
| Edge runtime | Local orchestration and offline inference |
| Evaluation | Public-facing functional and parity checks |

## Release status

**Inference runtime pending packaging and validation.** This repository is not yet a standalone runnable distribution. The earlier research prototype is not a substitute for the final inference engine.

Planned distribution: a platform-specific compiled runtime, approved model assets, versioned integrity manifest, user-facing launcher and documentation. Training notebooks, private datasets, experiment logs, custom algorithm source and credentials are excluded.

The goal is functional parity with a frozen internal release on identical hardware and settings. Parity is not yet demonstrated for this public package. No full-device latency, power or NPU claim is made here.

## Offline use

Model provisioning may require an initial download. Inference must use local files and must not require an internet connection. A missing runtime or model must fail explicitly rather than silently switching to a different model or cloud service.

## Release checks

- Both translation directions and local audio output
- Critical-information handling and explicit flags
- Model/version integrity and public/private output parity
- Offline execution and measured latency on the target platform
- Third-party redistribution permissions and notices

Distribution of compiled software and model weights does not guarantee protection against reverse engineering. Model assets and software licenses must be reviewed before publication.
