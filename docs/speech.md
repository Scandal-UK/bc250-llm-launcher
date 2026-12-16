# Offline speech synthesis and recognition

Speech models in `~/Models/Speech`: `en_GB-jenny_dioco-medium.onnx` and matching `.onnx.json` (preferred female voice, user approved); `en_GB-alan-medium` benchmarked; `whisper-base.en` faster-whisper CPU INT8 four threads. Hermes active venv has piper, faster_whisper, ctranslate2, onnxruntime. Alan Piper short 3.34s audio in .208s, long 90.65s in 2.95s; resident RSS ~460 MiB after repeated generation. Whisper load .268s, short .709s, long 11.23s, combined peak RSS ~873 MiB. Technical recognition imperfect (Vulkan/backend); no microphone currently, headset may be available later. Jenny quality approved but memory not independently measured. On-demand speech first; simultaneous speech+LLM not yet validated.

## Results and dependencies

| Measurement | Recorded result |
|---|---|
| Alan TTS short | 3.34 s audio in 0.208 s |
| Alan TTS long | 90.65 s audio in 2.95 s |
| Piper warmed resident RSS | ~460 MiB |
| Whisper CPU INT8 model load | 0.268 s |
| STT short / long inference | 0.709 / 11.23 s |
| Combined peak process RSS | ~873 MiB |
| Synthetic word error rate | Short 0%; extended ~0.43%; technical ~13.6% |

No swapouts were observed in the separate speech benchmark. These measurements are for the Alan baseline, not Jenny. Jenny has been listened to and approved; no separate memory measurement is yet recorded. Synthetic pronunciation and transcription are not proof of microphone quality.

Piper and faster-whisper packages are available in the active Hermes-managed venv along with ctranslate2 and onnxruntime. Find the current interpreter via `hermes doctor`. Do not install packages system-wide or use a stale hard-coded venv generation.

## Next experiment: coexistence with Qwen4

1. Start the [validated Qwen4 64K server](language-server.md) and [watchdog](memory.md), confirm idle headroom and responsiveness. Preserve a new log for each run.
2. Generate a short known phrase with the approved Jenny voice in a standalone on-demand process. Measure cold load, synthesis, peak system memory, swap and pressure, and confirm headroom returns after exit. Repeat only if the first is safe.
3. Separately recognise the prerecorded WAV using the base.en CPU INT8 Whisper model (four CPU threads). Measure peak/recovery and transcript; a microphone is not required.
4. Do not use the old combined benchmark unchanged for this experiment: it deliberately keeps both modules resident and imports both engines. Its ~873 MiB measured RSS exceeds the current idle margin above the watchdog threshold. Do not lower thresholds to force success.
5. If either process triggers the watchdog or makes the desktop unresponsive, record a failed coexistence test; design a sequential unload/reload workflow rather than assuming the GPU and CPU pools are independent.

Only after this gate integrate into Hermes. Voice activation and microphone capture remain unverified. A USB headset may be available later.
