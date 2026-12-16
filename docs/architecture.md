# Architecture and decisions

## Current implementation

The original Python/GTK3 launcher manages a single native llama-server child, polls readiness, optionally opens the browser and supports normal shutdown. Its local API uses an API key and loopback. It still has the original Qwen3 profiles; see [historical launcher](launcher.md). The manually validated Qwen4/Hermes server profile is documented in [language server](language-server.md); it has not yet been integrated into GTK. Separate native imaging/server CLI, speech engines and research scripts have been exercised independently.

## Accepted decisions

- Native Vulkan, unmodified upstream inference engines.
- Qwen4 as primary; original GPT-OSS specialist; optional GPT-OSS Heretic for chat. Keep Qwen4's validated 64K text configuration, with Q8_0 K/V, host prompt cache disabled and no context checkpoints. Keep ordinary prompt caching.
- One heavyweight inference workload resident at a time. CPU speech consumes the same physical memory; coexistence must be measured. Do not enforce a blanket one-process rule that would prevent safe lightweight composition.
- Keep API endpoints loopback-only. The manual benchmark server did not configure authentication; the legacy launcher does. Review scoped permissions for model tool calls, especially writes and shell execution.
- Use the native upstream Web interfaces and APIs where sufficient; no custom imaging frontend or mandatory DGL workflow.
- Models, credentials, private logs and generated media remain outside Git.

## Planned resource manager — not implemented

Extract lifecycle, readiness, configuration and resource management from GTK now that there are multiple concrete engines. Keep profile-specific command construction separate and testable. Use the existing native executables and model files.

1. Acquire exclusive heavyweight ownership before launching an engine; reject or queue conflicts. Release ownership only when the old process has stopped and the memory recovery policy is satisfied.
2. Track actual child process identities and groups, not just a fixed port or process name. Gracefully stop, time out and clean up children; cancel outstanding agent requests before relaunching the server. Terminal closure was not sufficient in an observed Hermes run.
3. Poll readiness, monitor physical RAM, swap and PSI, and preserve unique per-run logs. Reuse the validated watchdog while designing the integration; do not silently lower its thresholds.
4. Keep agent/session state independent of the inference process lifecycle. Persistent sessions must survive a deliberate stop/switch where supported.
5. Route heavy text, separate vision, imaging and specialist workloads through explicit profiles. Only permit lightweight speech composition after the [coexistence gate](speech.md); otherwise use sequential execution.

Use small testable functions, data-driven model profiles, and deterministic unit/integration tests for lifecycle and failure paths. No speculative tool-routing implementation yet. Acceptance tests should cover exclusive ownership, start failure, readiness timeout, graceful shutdown, orphan request cancellation, clean switching and log preservation. GPU-specific tests must run on the actual BC-250.

## Imaging decisions (30 November 2026, still accepted)

Use unmodified stable-diffusion.cpp with Vulkan. Klein 4B default, 1024 square, 512 VAE tiles, four Euler steps, CFG 1, auto-fit and flash attention. Native Web UI handles generation, reference editing and model selection; user recipes pair components. Cache eviction and 60-second idle unloading verified. Standalone Real-ESRGAN x4plus uses sd-cli, tile 128. A later launcher action can select files and display progress. Stop the language server before imaging; release imaging weights before returning to language inference. Authentication and integration remain pending. See [server setup](imaging-server.md) and [upscaling](upscaling.md).

## Open decisions

Actual process supervisor mechanism, speech coexistence policy, agent routing, persistent preferences, and final clock/thermal policy remain open. Video generation is deferred. See [roadmap](roadmap.md).
