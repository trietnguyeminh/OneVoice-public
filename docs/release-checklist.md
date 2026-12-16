# Inference release acceptance checklist

No production runtime or model bundle is published yet. This checklist is an acceptance gate, not evidence of completion.

| Gate | Evidence required |
|---|---|
| Frozen runtime | Internal version and source/build provenance; no substitution of models or decoding rules |
| Model assets | Exact asset hashes; permitted redistribution; third-party license notices |
| Both directions | Real audio VI→EN and EN→VI; transcripts, translations, decisions and audible WAV |
| Critical verification | Expected accepted and flagged examples; flagged turns must not publish audio |
| Public/private parity | Same model hashes, configuration, input hashes and target device; compare transcripts, translations and decisions; compare waveform or independently measured speech quality |
| Offline | Disconnect all network interfaces; run representative inference cases; no external calls |
| Performance | Measure cold/warm latency, processing time relative to audio duration, memory and device details; do not infer live latency from file-mode wall time |
| Packaging | Platform-specific binary, native libraries, verified integrity manifest, dependency and license inventory, no training data or source archives |
| Publication | Trusted release channel and independently distributed manifest SHA-256; no private notebooks or secrets |

Only the launcher and contract are currently public. A passing launcher fixture test is not a passing speech translation test.

## Report comparison

Run the same audio in the same direction on the same device using the frozen private reference and the proposed public bundle. Save each diagnostic JSON as a separate file. Compare using:

    python tools/compare_reports.py --private private.json --public public.json

The comparison includes the input hash, model fingerprint, model-manifest hash, platform tag, text and decision. It separately reports identical committed WAV bytes. Independently verify the same physical device, software/precision settings, audio quality and offline operation. Report equality alone is insufficient to certify parity.
