# Offline speech synthesis and recognition

Updated 18 December 2026. Speech is no longer only a standalone experiment: both Piper TTS and faster-whisper CPU INT8 STT have been exercised through Hermes, and a MiniCPM5-plus-speech concurrency test passed. This does **not** establish safe coexistence with the larger Qwen4 profile or with image generation.

## Models and runtime

Speech assets are under `~/Models/Speech`. The approved voice is Piper Jenny (`en_GB-jenny_dioco-medium.onnx` and matching `.onnx.json`). An earlier Alan voice was used for baseline timing. Recognition uses `whisper-base.en` with faster-whisper, CPU INT8 and four threads. The Hermes-managed Python environment provides `piper`, `faster_whisper`, `ctranslate2` and `onnxruntime`; use `hermes doctor` to identify the active environment rather than hard-coding a versioned venv path.

## Standalone engine measurements

The 17 December speech benchmark recorded the following results. These are measured on the speech-only setup, not with the language model resident.

| Operation | Time | Audio duration | Peak process RSS | Notes |
|---|---:|---:|---:|---|
| Piper load | 1.561 s | — | 177 MiB | Initial load |
| Piper short TTS | 0.213 s | 3.36 s | 251 MiB | RTF 0.063 |
| Piper long TTS | 4.070 s | 90.58 s | 383 MiB | RTF 0.045 |
| Piper technical TTS | 0.516 s | 11.87 s | 422 MiB | RTF 0.043 |
| Whisper load while Piper resident | 0.450 s | — | 562 MiB | Both engines resident |
| Whisper short STT | 0.786 s | 3.36 s | 682 MiB | WER 0% |
| Whisper long STT | 10.235 s | 90.58 s | 848 MiB | WER 0% on repeated synthetic text |
| Whisper technical STT | 0.936 s | 11.87 s | 807 MiB | WER 13.6% |

The benchmark used four CPU threads. Lowest available system memory during the speech-only run was about 2.20 GiB. Swap use increased during the long transcription; the speech benchmark therefore provides a workload baseline, not a claim of zero paging. Repeated short STT checks after the long run were around 0.75–0.77 s with zero WER on the synthetic phrase. Technical vocabulary remains a weakness (`Vulcan` was transcribed for `Vulkan`). Synthetic audio does not establish microphone or noisy-room performance.

## MiniCPM5 plus speech concurrency gate — PASS

On 17 December, Piper and Whisper were exercised alongside a resident MiniCPM5 language workload. The recorded speech run retained a minimum of approximately 2.39 GiB available RAM, speech-process RSS around 850 MiB, swap growth around 195 MiB and peak memory PSI around 0.45%. During concurrent LLM generation, available RAM reached approximately 2.20 GiB, peak PSI was around 0.68%, and swap growth was around 542 MiB. The desktop remained usable and the test completed.

| Metric | LLM baseline | LLM with speech | Change |
|---|---:|---:|---:|
| Generation rate | 125.91 tokens/s | 114.63 tokens/s | −8.96% |
| Speech task duration | 21.39 s | 23.33 s | +9.1% |

This is a successful measured coexistence case for the tested MiniCPM5 profile and speech workload. It is not a universal concurrency guarantee. It must not be extrapolated to Qwen4 64K, vision, FLUX image generation, or different speech models/longer recordings. Keep the watchdog and monitor available RAM, swap growth and PSI.

## Hermes integration — PASS

Hermes Agent v1.0.6 was upgraded and configured with custom provider `bc250`; `minicpm5` was selected as its default model. `hermes doctor` passed all checks and a model smoke test returned `OK` in 2.151 s.

- TTS: Hermes discovered and invoked `text_to_speech`; Piper generated a valid 22.05 kHz mono MP3 (28,543 bytes). The tool call took 2.061 s and the complete agent interaction took 21.003 s.
- STT: after moving the integration import to `speech.transcription.transcriber`, Hermes successfully transcribed the prerecorded sample. The local Whisper test completed in 2.682 s.

These are functional integration checks, not a full conversational voice loop. Microphone capture, wake-word/activation, streaming speech, interruption and end-to-end latency remain unverified.

## Operational policy and next work

1. Retain Piper Jenny as the approved voice and faster-whisper `base.en` CPU INT8 as the current recognition model.
2. Use the successful MiniCPM5 concurrency result as the current supported speech-composition baseline. Keep memory monitoring active.
3. Do not claim Qwen4-plus-speech coexistence is validated. If that combination is needed, run a separate controlled test with the existing watchdog and a fresh evidence file.
4. Implement speech through Hermes' existing tools rather than creating a parallel speech framework.
5. Add microphone capture and interactive voice only after a deliberate UX and lifecycle design.

Raw results: `evidence/speech-2026-12-17.json`, `evidence/minicpm5-speech-baseline.json`, `evidence/minicpm5-speech-concurrent.json`, and `evidence/hermes-piper-smoke.jsonl`.
