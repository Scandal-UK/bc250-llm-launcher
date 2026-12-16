# BC-250 Local AI

A native Vulkan local AI workstation project for the AMD BC-250, developed on CachyOS/XFCE. The goal is a practical local assistant for engineering, research, conversation, vision, speech and image generation without compromising normal desktop use. Heavyweight workloads run on demand, one at a time.

## Current status — 16 December 2026

| Workload | Selected configuration | Status |
|---|---|---|
| Language and coding | Qwen4-35B-A3B UD-IQ2_XXS; GPT-OSS original specialist; optional GPT-OSS Heretic chat | Primary model selected; manual launch verified |
| Agentic research | Hermes + Qwen4, 65,536 context, Q8 K/V, host prompt cache and context checkpoints disabled | Six web tasks completed with responsive desktop |
| Vision | Qwen4 F16 projector, separate 16K profile | Synthetic vision checks passed; Hermes integration untested |
| Speech | Piper Jenny (British female), faster-whisper base.en CPU INT8 | Engines validated separately; voice approved; coexistence pending |
| Image generation/editing | FLUX.2 Klein 4B default, 9B alternative | Native Vulkan CLI and 4B Web UI verified |
| Upscaling | Real-ESRGAN x4plus, tile 128 | CLI verified through 8192 square output |
| Video generation | LTX-2.3 and alternatives evaluated | Deferred; quality inadequate |
| GTK3 launcher | Existing initial three-model implementation | Needs integration update; not the current model profiles |

## Getting started

- [Hardware and software baseline](docs/hardware.md)
- [Current model files, native build and manual language-server launch](docs/language-server.md)
- [Hermes and OpenCode configuration](docs/hermes.md)
- [Memory safeguards and the 64K breakthrough](docs/memory.md)
- [Existing GTK launcher installation and usage](docs/launcher.md) — historical implementation; do not mistake its old model defaults for the current recommendations.

Use loopback-only local endpoints. Do not run multiple heavyweight engines simultaneously. CPU speech is not a separate physical memory pool. Keep the memory watchdog active during new coexistence experiments.

## Research and development

[Research index](docs/index.md) is the entry point for all detailed findings. [Model selection](docs/model-capabilities.md), [benchmarks](docs/benchmarks.md), [architecture](docs/architecture.md) and [roadmap](docs/roadmap.md) record why decisions were made and what remains unverified. [Handover](HANDOVER.md) identifies the next experiment.

Native llama.cpp and stable-diffusion.cpp with Vulkan were chosen to control offloading, context, cache, and model selection without additional runtimes or containers. Existing browser frontends and local APIs are preferred over custom interfaces. No upstream source patches are required for the accepted profiles.

This documentation is versioned independently of the executable launcher. The update does not modify code, install models, change system settings or authorise deletion of old weights. Do not commit GGUFs, credentials, generated media, private session transcripts or unsanitised logs. Raw evidence locations are recorded in [the evidence register](benchmarks/evidence.md).

## References

- [llama.cpp](https://github.com/ggml-org/llama.cpp)
- [stable-diffusion.cpp](https://github.com/leejet/stable-diffusion.cpp)
- [BC-250 local AI container approach](https://github.com/duncandoestech/bc250-local-ai)
- [BC-250 experiments and benchmarks](https://github.com/akandr/bc250)

This launcher is a separate project. No licence has yet been selected for the launcher in the recorded documentation; review before publication or accepting contributions.
