# Architecture and decisions

## Current runtime

The BC-250 uses native Vulkan inference engines with local APIs. `llama.cpp` serves language models on loopback port 8080; `stable-diffusion.cpp` provides the native imaging server/UI on loopback port 1234. Hermes Agent v1.0.6 connects to the language API through custom provider `bc250`; MiniCPM5 is the current Hermes default. Qwen4 remains a separately validated, higher-capability 64K engineering/research profile. The original Python/GTK3 launcher still reflects its earlier Qwen3-era implementation and is not yet the orchestration layer for the current workloads.

Speech is executed on CPU through Hermes tools: Piper TTS and faster-whisper STT. A measured MiniCPM5-plus-speech concurrency test passed. The same result does not establish Qwen4-plus-speech or imaging-plus-language coexistence. The BC-250 has a shared physical memory pool; CPU execution is not free of GPU-memory pressure. An 18 December sequential lifecycle test verified FLUX.2 Klein 4B generation, 60-second imaging residency expiry, subsequent MiniCPM5 load/inference, and final unload. It did not test simultaneous imaging and language inference; see [imaging lifecycle results](imaging.md).

## Accepted decisions

- Native Vulkan and unmodified upstream inference engines. Use supported build flags, runtime arguments and model selection; do not patch third-party source.
- Keep the validated Qwen4 64K text profile: Q8_0 K/V, `--cache-ram 0`, `--ctx-checkpoints 0`, ordinary prompt caching retained, parallelism 1. Full-context and indefinite stability remain unproven.
- Use MiniCPM5 as the current Hermes default, with Piper and Whisper speech tools available. Its measured concurrency pass is workload-specific.
- Keep `llama.cpp` and `stable-diffusion.cpp` endpoints loopback-only.
- Reuse native browser interfaces and OpenAI-compatible APIs where sufficient; avoid a bespoke imaging frontend.
- Keep models, credentials, private logs and generated media outside Git. Do not delete candidate models without explicit approval.

## Resource-management direction

Build a small workload supervisor around the existing native executables, not a replacement inference engine. Separate engine profiles and command construction from lifecycle policy. Required responsibilities:

1. Exclusive ownership for heavyweight language/vision/imaging workloads unless a specific coexistence combination has passed an acceptance test.
2. Explicit process groups, graceful stop, bounded termination and orphan-process detection. Hermes requests must be cancelled/drained before a router restart; in-place model switching keeps the router endpoint alive, but active-request behaviour during a switch still needs an explicit acceptance test.
3. Readiness checks for each local API, health/status reporting and deterministic start/stop/switch behaviour. For llama.cpp router-managed models, `/v1/models` reporting `loaded` is not sufficient: extract the child server's dynamic `--port`, poll its `/health` endpoint until HTTP 200, then make the routed request. Handle `model is already running` from `/models/load` as an existing state. Use bounded retries for the first routed request after startup.
4. Memory/PSI/swap monitoring with the existing watchdog safeguards; do not silently lower thresholds.
5. Workload routing: text to llama.cpp, imaging to stable-diffusion.cpp, speech to CPU tools. Keep the independent engines independent.
6. Preserve logs and benchmark evidence, with unique output paths per run.

Implement lifecycle logic with small functions and TDD. Do not over-generalise before defining the actual process contract for each engine.

## Not yet implemented or validated

The resource manager, unified GTK integration, automatic routing, active-request safety during model switches, microphone capture, voice interruption, Qwen4-plus-speech coexistence and language-plus-imaging coexistence remain outstanding. The current MiniCPM5 concurrency result must not be used to waive those gates.


## Implementation increment — `workload-supervisor`

The first code increment adds `bc250_ai.service_manager.ServiceManager` and focused tests. It owns the two native server process groups independently: the llama.cpp router on port 8080 and the stable-diffusion.cpp server on port 1234 may both remain running. This is intentional; exclusivity applies to heavyweight model residency and inference, not to the lightweight server daemons themselves.

The manager reproduces the recorded clean-start arguments, refuses to launch a duplicate when a service port is already occupied, records each service's output separately, and supports bounded process-group shutdown. Its listener check establishes only that a TCP socket accepts connections. It does not claim that a routed model worker or imaging model is ready.

The model-level workload coordinator, dynamic llama.cpp worker health gate, imaging job completion/residency tracking, memory watchdog integration, orphan recovery across launcher restarts, and GTK integration are not part of this increment yet. The existing `~/memory-watchdog.py` remains external and its source must be reviewed before integration. No memory thresholds or workload concurrency claims are changed by this code.


The committed `memory-watchdog.py` on `main` has now been reviewed. Its policy is three consecutive one-second samples below 512 MiB MemAvailable, above 10% full-memory PSI avg10, or more than 2,048 MiB swap growth from the monitor's startup baseline. It sends SIGTERM through a pidfd and escalates to SIGKILL after three seconds. The feature branch adds a reusable `scripts/memory_watchdog.py` with an explicit expected process name (`llama-server` or `sd-server`) and unit tests for the unchanged thresholds and consecutive-sample reset behaviour. The original `main` script is not modified.

The watchdog lifecycle is now implemented in `bc250_ai.watchdog_manager.WatchdogManager` and composed into `ServiceManager`:

- Starting the imaging server starts a separate watchdog against the `sd-server` PID. If the watchdog cannot be started, the imaging service is stopped rather than left unmonitored.
- The router is never passed to the memory watchdog. The caller periodically invokes `ServiceManager.sync_llm_worker()`; the watchdog manager reads direct children across all router threads in procfs and attaches only to a single `llama-server` child.
- No worker means no new watchdog. If a previously watched worker has become orphaned from the router but remains alive, its watchdog is retained. A replacement worker is not adopted until the previous target has exited. Multiple matching children are treated as an error rather than choosing one arbitrarily.
- Each watchdog runs in its own process group, writes a unique JSONL sample file and diagnostic log under the launcher state directory, and is stopped before its corresponding server process group. The watchdog process never owns or terminates a different target during normal shutdown; only its own safety policy can terminate the watched target.
- Service process-group checks inspect procfs and ignore zombie members, so an exited leader or unreaped zombie does not cause shutdown to wait indefinitely while live descendants are absent.
- The original thresholds and pidfd TERM/KILL policy remain unchanged. The watchdog now handles target-exit races without an uncaught procfs error.

The worker synchronisation method is deliberately explicit: a future GTK or workload-controller polling loop must call it while the router is running. That UI/controller polling integration, workload-level model exclusivity, and model readiness coordination remain outstanding. Unit tests cover process-name validation, direct-child discovery, duplicate and orphan cases, monitor replacement, shutdown, and service integration. These tests still need to be run on the BC-250 after this increment.


## Integrated launcher status — 18 December 2026

The `workload-supervisor` branch now includes a configuration-driven GTK3 launcher, preset parser, router workload manager and service recovery path.

- Named presets are read from `~/bc250-models.ini`; the `[*]` global defaults are excluded from the model list. Model paths and context sizes come from the preset file. Optional JSON metadata controls only display names, roles and recommendation markers.
- MiniCPM5 is the default UI selection when configured. This does not alter Hermes configuration. Every other named preset remains selectable.
- The router model manager unloads existing model residency before switching. Changing the GTK preset while the router is running initiates this in-place switch; the selector is disabled until the replacement worker is healthy. It requires both a router-reported loaded state and HTTP 200 from the worker's dynamically assigned `/health` port before declaring the model ready.
- Imaging hand-off unloads all router-reported loaded/loading models before starting the imaging server. Loading a language model is refused while the imaging server is running; this avoids silently terminating an in-flight image-generation request.
- The GTK polling loop synchronises the router worker watchdog and reaps failed service leaders, including surviving process-group children. Service and workload operations run outside the GTK event loop.
- A GitHub Actions workflow runs the Python test suite on branch pushes and pull requests.

The automated tests use mocked processes and HTTP responses; they do not launch Vulkan inference or validate memory behaviour. The hardware acceptance run is still required. In particular, imaging readiness currently means the TCP listener accepts connections; image model loading, queue draining and job completion are not yet integrated into the launcher. Hermes request cancellation and speech/vision workflows remain separate.
