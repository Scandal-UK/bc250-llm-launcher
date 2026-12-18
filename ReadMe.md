# BC-250 Local AI

A native Vulkan local AI workstation project for the AMD BC-250, developed on CachyOS/XFCE. The aim is a practical local assistant for engineering, research, conversation, vision, speech and image generation while keeping the desktop usable.

**Current project status: 18 December 2026.** Start with [HANDOVER.md](HANDOVER.md) for the validated configurations and exact next steps. The [research index](docs/index.md) links the detailed evidence.

## Workload status

| Workload | Current position |
|---|---|
| Language and coding | Qwen4 remains the validated high-capability engineering profile. MiniCPM5 is now configured as the default Hermes model for the lighter agent workflow. |
| Agent runtime | Hermes Agent v1.0.6, custom provider `bc250`, local endpoint on port 8080; doctor checks and a model smoke test passed. |
| Speech | Piper TTS and faster-whisper CPU INT8 STT both work through Hermes. Standalone and MiniCPM5-concurrent tests passed; see [speech results](docs/speech.md). |
| Vision | Separate Qwen4 F16 projector profile passed synthetic image checks; Hermes integration is not yet validated. |
| Image generation/editing | Native stable-diffusion.cpp Vulkan; FLUX.2 Klein 4B is the default, 9B is an alternative. Sequential FLUX residency expiry and MiniCPM5 hand-off verified; simultaneous imaging-plus-language inference remains untested. |
| Upscaling | Real-ESRGAN x4plus CLI verified through 8192×8192. |
| Video generation | Evaluated and deferred because output quality was not useful. |
| GTK3 launcher | Configuration-driven model selection, router/imaging service controls, worker readiness and watchdog lifecycle integration are implemented on `workload-supervisor`; hardware acceptance is pending. |

## Runtime architecture

- `llama.cpp` OpenAI-compatible API: `127.0.0.1:8080`.
- `stable-diffusion.cpp` native server/UI: `127.0.0.1:1234`.
- Speech runs independently on CPU through Hermes' Piper and faster-whisper integrations.
- The BC-250 has shared physical memory: CPU speech and GPU inference still compete for the same RAM. The MiniCPM5 concurrency test passed with measured overhead; do not extrapolate that result to Qwen4 or heavy image generation.
- Keep endpoints loopback-only and retain memory safeguards. Sequential FLUX-to-MiniCPM5 resource hand-off is verified; heavy imaging has not been validated concurrently with language inference.

## Development constraints

Use native Vulkan and supported upstream options. Do not patch third-party source code, change system tuning to make a benchmark pass, or delete model files without explicit approval. Keep raw logs, credentials, models and generated media outside Git.

## Documentation

- [Engineering handover](HANDOVER.md) — validated commands, configuration and immediate next steps.
- [Current launcher guide](docs/launcher.md) — preset discovery, service controls and workload hand-off.
- [Research index](docs/index.md) — detailed topic documents.
- [Architecture and decisions](docs/architecture.md) — process and resource-management design.
- [Benchmark results](docs/benchmarks.md) and [evidence register](benchmarks/evidence.md).
- [Hermes configuration](docs/hermes.md), [speech](docs/speech.md) and [memory](docs/memory.md).

The GTK launcher and its installation instructions are historical snapshots, not the authoritative description of the current runtime.
