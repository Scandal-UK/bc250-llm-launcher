# Multimodal understanding

Qwen4 F16 projector `~/Models/Qwen4-35B-A3B/mmproj-F16.gguf` (~858 MiB), use 16K direct server, lazy on, `--mmproj` path, optionally `--no-mmproj-offload` for CPU. Vulkan 9/9 synthetic checks correct, 38.89s, PSI spikes up to25.95%, CPU 8/9 exact (units formatting only), warm 29.44s with cached prompts. Native video input advertised, not validated; three-frame image sequence is not native video. Vision not validated alongside 64K Hermes. Separate profile required.

The benchmark tested visual extraction on synthetic fixtures. The CPU projector comparison was a warm run and the elapsed times are not a fair hardware-speed comparison. Keep units in strict acceptance tests when requested. The recorded separate configuration used a 16K context, so it is not eligible for this Hermes version. Do not attach the projector to its 64K server without a fresh memory experiment.

## Reproduction and scope

Use the Qwen4 model and matching projector, with lazy mode enabled and 16K runtime context; pass `--mmproj ~/Models/Qwen4-35B-A3B/mmproj-F16.gguf`, optionally `--no-mmproj-offload` for CPU. Use the existing vision benchmark script and same fixtures; the complete prior launcher flags are not preserved in the handover, so do not call a newly composed command a verified reproduction. Results are indexed in [evidence](../benchmarks/evidence.md).

Native video input remains untested. Distinguish video understanding from [video generation](video.md). Future integration needs a separate profile or a smaller model that fits the actual agent context and memory requirements.
