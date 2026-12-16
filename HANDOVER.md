# Resume the BC-250 project

Updated 16 December 2026. This is a resume point, not a second copy of the technical documentation. Read [README](ReadMe.md) and [research index](docs/index.md) for scope and authoritative findings.

## Where we stopped

The selected Qwen4 text/Hermes configuration completed all six web research cases with a responsive desktop. The crucial change was Q8_0 KV caches plus disabling the additional host prompt cache and context checkpoints, while retaining ordinary prompt caching. The run was warm; indefinite stability and a fully populated 64K context remain unproven. Piper Jenny is the approved voice; Whisper base.en and Piper were tested separately from Qwen4.

## Resume here

1. Use the exact [validated 64K server command](docs/language-server.md) and [Hermes configuration](docs/hermes.md).
2. Keep the [watchdog](docs/memory.md) active and follow the [speech coexistence experiment](docs/speech.md). Test Jenny on demand, then Whisper separately. Do not start both resident processes or reduce memory safeguards. Use prerecorded audio; a microphone is not to hand.
3. If coexistence is not sustainable, design sequential unload/reload. Then implement the [resource manager](docs/architecture.md) and update GTK, following the [roadmap](docs/roadmap.md).

Do not restart model selection, repeat completed benchmark suites without a reason, patch upstream software, alter clocks/kernel settings, or delete candidate models without explicit agreement. Stay with native Vulkan and fish-compatible commands. Collaborate at peer level: reproducible experiments, independent acceptance tests, small readable functions and TDD. Explain what measurements establish and what they do not.

Results and archived filenames are indexed in [benchmarks](docs/benchmarks.md) and the [evidence register](benchmarks/evidence.md). The original executable launcher is unchanged and its November defaults are historical. This documentation snapshot is based on the latest available 30 November repository archive plus the subsequent recorded research; an actual Git checkout was not available for verification.
