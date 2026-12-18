# BC-250 local AI — engineering handover

Updated 18 December 2026. This is the current working record; older repository documentation and launcher defaults are historical where they conflict with this file. Continue from the next experiment, not from installation.

## Current orchestration state

Hermes v1.0.6 now defaults to MiniCPM5 through provider `bc250`. Piper TTS and faster-whisper STT are functional Hermes tools. MiniCPM5-plus-speech concurrency passed a measured test; Qwen4-plus-speech and language-plus-imaging have not been validated. The immediate engineering task is workload lifecycle/orchestration, not more model selection or speech-engine discovery.

## Objectives and working agreement

Dan is an experienced C#/.NET engineer. Collaborate at peer level, use small reproducible experiments, TDD and independent acceptance tests. Prefer exact copy/paste fish commands; omit `cd` for llama.cpp commands. Avoid unnecessary troubleshooting branches and do not patch upstream inference software. Use native Vulkan, not ROCm, Ollama or containers. Browser UI and OpenAI-compatible APIs are preferred. All benchmark clocks are deliberately low; memory sustainability precedes performance tuning. Keep one heavyweight inference workload resident at a time. Do not delete models until explicitly approved. User wants a practical local assistant for coding, research, general chat, vision, speech and imaging; video generation has been deprioritised because quality was inadequate.

## Hardware and software baseline

- AMD BC-250, 16 GB shared GDDR6, patched community BIOS, 512 MiB VRAM reservation, 40 CUs and eight CPU cores unlocked. CachyOS, XFCE, fish, Limine; 2 TB NVMe.
- Kernel `7.3.6-1.453-cachyos-bore-bc250`. Relevant boot parameters: `ttm.pages_limit=3670016 amdgpu.sched_policy=2 amdgpu.vm_update_mode=0 amdgpu.bc250_cc_write_mode=3 amdgpu.bc250_gfx_eop_events=2 systemd.zram=0 zswap.enabled=1 zswap.max_pool_percent=25 zswap.compressor=lz4 mitigations=off amdgpu.cs_legacy_8core_metrics=1`. GTT 14 GiB, Linux usable RAM ~14 GiB, swap ~31 GiB. These are shared resources, not additive independent memory pools. No further system tuning planned.
- llama.cpp `~/Projects/llama.cpp`, build 13005 / `0a069810e`, Vulkan RADV gfx1013. Build with `cmake --fresh -B build -DGGML_VULKAN=ON -DCMAKE_BUILD_TYPE=Release` and `cmake --build build --config Release -j 6`. Dependencies vulkan-headers, vulkan-icd-loader, shaderc, spirv-headers.
- stable-diffusion.cpp `~/Projects/stable-diffusion.cpp`, master-1158-b3319c0, Vulkan0. Hermes Agent v1.0.6, custom provider `bc250`, default model `minicpm5`; OpenCode 1.19.6.

## Validated Qwen4 specialist profile (not the current Hermes default)

```fish
./build/bin/llama-server \
    -m ~/Models/Qwen4-35B-A3B/Qwen4-35B-A3B-UD-IQ2_XXS-00001-of-00002.gguf \
    -ngl 99 -c 65536 --lazy-mode on -fa on \
    --cache-type-k q8_0 --cache-type-v q8_0 \
    --cache-ram 0 --ctx-checkpoints 0 \
    --parallel 1 --temp 1.0 --top-p 0.95 --top-k 20 --min-p 0.0 --seed 42 \
    --chat-template-kwargs '{"reasoning_effort":"low"}' \
    --host 127.0.0.1 --port 8080
```

Qwen4 split GGUF has two shards, 21.78 GiB on disk, disk-backed ngram embeddings via lazy mode. Do not add vision projector to this profile without testing. Hermes custom endpoint `http://127.0.0.1:8080/v1`, key `local`, exact absolute model path `/home/scandal/Models/Qwen4-35B-A3B/Qwen4-35B-A3B-UD-IQ2_XXS-00001-of-00002.gguf`. `hermes config set model.context_length 65536`, `hermes config set terminal.backend local`, `hermes config set model.reasoning_effort low`. Hermes also had a reasoning effort setting in YAML that needed dictionary form (`enabled: true`, `effort: low`) with correct indentation; exact parent was not captured, so inspect actual config before editing. Qwen4 rejects medium/minimal/max; supports low/high/xhigh/off. Hermes enforces 64,000 minimum in `agent/agent_init.py` `_enforce_minimum_context`; 16K/32K direct API works but Hermes refuses. Do not fake context or provider, or patch source.

Hermes Agent was upgraded to v1.0.6 on 17 December and configured with custom provider `bc250`; `minicpm5` is now the default model. `hermes doctor` passed all checks and a one-turn smoke test returned `OK` in 2.151 s. The endpoint remains `http://127.0.0.1:8080/v1`, key `local`. TTS Piper and faster-whisper STT are now integrated and both passed functional Hermes tool tests; see [speech](docs/speech.md). Earlier CLI toolsets included web, browser, terminal, file, code execution, vision, video analysis, skills, task planning, memory, context engine, session search and clarification. Verify current tool enablement with `hermes doctor` rather than assuming every previously enabled tool remains active.

## Critical memory finding

Default llama.cpp `--cache-ram 8192` and `--ctx-checkpoints 32` are inappropriate for this workload on shared RAM. They are limits, not necessarily startup allocations. Keep ordinary prompt caching enabled. F16 64K completed six research tasks but desktop froze, swap grew ~8.87 GiB. Q8_0 alone saved roughly 1 GiB at startup but watchdog killed server during WR-02: RAM 218,171,183 MiB in consecutive samples; PSI and swap limits not breached. Disabling both additional caches with Q8_0 gave the first sustainable run. Cannot isolate which cache contributed most, and full 64K occupancy or indefinite operation is not proven.

Watchdog `~/memory-watchdog.py`: `python ~/memory-watchdog.py (pgrep -x llama-server)`; samples every second, terminates after three consecutive samples below 512 MiB available RAM, above 10% full PSI avg10, or above 2 GiB additional swap; SIGTERM then SIGKILL after 3s. Hardcoded log `~/qwen4-memory-16k.jsonl` despite current 64K profile. Preserve logs before reruns. Keep thresholds unchanged. Check `free -h`, `cat /proc/pressure/memory`, `cat /sys/class/drm/card*/device/mem_info_gtt_used`.

Latest run was warm: outstanding Hermes requests resumed after server relaunch despite terminal closure, then full suite started. Cause of surviving requests unverified; inspect process lifecycle later. Desktop responsive throughout. `python ~/hermes-web-benchmark.py --fresh` completed all six. Raw evidence bundled under evidence/. 2039 samples spanning 2040 seconds; available RAM 1127.90 -> 800.81 MiB, minimum 693.74; swap 1518.68 -> 1557.42 MiB (+38.73); peak full PSI 1.26%, final 0; no violations. About 4.5 min idle observation. GTT ~11.96 -> 12.08 GiB during suite (previous analysis). No further cache quantisation needed now.

| Case | Seconds | Output tokens | Calls | Errors |
|---|---:|---:|---:|---:|
| WR-01 Python release | 43.00 | 1064 | 2 | 0 |
| WR-02 PEP750 | 220.16 | 5718 | 7 | 2 |
| WR-03 PEP758 | 80.28 | 2495 | 3 | 0 |
| WR-04 z486 releases | 166.30 | 3442 | 3 | 0 |
| WR-05 false GIL claim | 431.65 | 8053 | 16 | 1 |
| WR-06 Venus phosphine | 603.73 | 8512 | 11 | 0 |
| Total | 1545.11 | 29284 | 42 | 3 |

All exit codes zero; 644540 input tokens, 186030 cache reads (28.9%). Original F16 1417.03s, 34789 output, 74.8% cache reads. Different tool paths and warm start confound speed comparison. Answers broadly satisfactory on recorded evidence; not independently live-verified. Exit zero is not a guarantee of factual correctness.

## Model selection and language evaluation

Retain Qwen4 primary engineering/general/agent model; GPT-OSS original specialist reverse engineering; GPT-OSS Heretic alternative general chat for edge cases. No deletion yet. Total selected language files ~44.32 GiB (excluding projector). Heretic is not intended for coding or reverse engineering; user can delegate those to another model.

| Model | Weight file size GiB | pp512 t/s | tg128 t/s |
|---|---:|---:|---:|
| Qwen3.5 9B Q4_K_M | 5.28 | 551.52 | 58.44 |
| Qwen3-Coder 30B A3B UD-IQ2_M | 10.09 | 771.13 | 119.53 |
| Qwen3.6 35B A3B UD-IQ2_M | 10.72 | 796.15 | 101.01 |
| GPT-OSS 20B MXFP4 | 11.27 | 986.04 | 112.15 |
| Qwen3.8 27B IQ3_S | 11.20 | 167.07 | 21.26 |
| Qwen4 35B A3B UD-IQ2_XXS (lazy) | 21.78 disk | 632.29 | 68.24 |

Bench `./build/bin/llama-bench -m <file> -ngl 99 -fa 1 -p 512 -n 128 -r 5` (add `--lazy-mode on` for Qwen4). GPT-OSS `~/Models/gpt-oss-20b-MXFP4.gguf`, 32K Q8 caches for agent/RE, temp .2 seed42, medium reasoning. Heretic MXFP4_MOE from bartowski/p-e-w_gpt-oss-20b-heretic-GGUF, 16K conversational. GP tests: original Qwen3.5 8/8 complete, original GPTOSS 7/8, Qwen Heretic 7/8, GPTOSS Heretic 6/8; all ten factual checks correct. No compelling factual improvement; quantisation and single runs confound comparison.

OpenCode custom provider `@ai-sdk/openai-compatible`, same endpoint/key/model, context65536 output8192 for Qwen4, tool_call true, reasoning true, low effort, edit/bash ask, external_directory/webfetch/websearch deny. Agent tests AE01 CRC32, AE02 fixed-point reverse engineering, AE03 .NET expiring cache TDD, AE04 repair stale eviction race. Qwen4 scores 100/100/80/90 =92.5 mean, GPTOSS 99/97/27/20 =60.75. Coder 100/86/provisional55, stopped by user. Scores subjective; independent acceptance tests are stronger evidence. Qwen4 AE03 30 own tests passed but deterministic stale deletion regression failed; AE04 31 own and 13 independent passed, fix uses global lock and record equality, not ideal. AE03 peak memory very high under old caching. Rerun only if useful, not automatically.

Important engineering oracle: stale eviction must remove only the observed entry, not a fresh replacement; immutable reference identity and conditional ConcurrentDictionary removal preferred. TimeProvider fake package Microsoft.Extensions.TimeProvider.Testing, namespace Microsoft.Extensions.Time.Testing. RE01 reflected CRC32 polynomial EDB88320, empty 0, 123456789 CBF43926. RE02 masked I/O polling detects change relative to pre-write baseline, not confirmation of target. RE03 signed 32x32 product, bits47:16 wrap to signed32, widened addition then clamp signed16; test vectors outputs 32767,-1,32767,-32768,0,0. Qwen4 standalone RE03 low 94, high82; RE02 high95, RE01 high78, CS01 high68 (static subjective).

## Vision and speech

Qwen4 F16 projector `~/Models/Qwen4-35B-A3B/mmproj-F16.gguf` (~858 MiB), use 16K direct server, lazy on, `--mmproj` path, optionally `--no-mmproj-offload` for CPU. Vulkan 9/9 synthetic checks correct, 38.89s, PSI spikes up to25.95%, CPU 8/9 exact (units formatting only), warm 29.44s with cached prompts. Native video input advertised, not validated; three-frame image sequence is not native video. Vision not validated alongside 64K Hermes. Separate profile required.

Speech assets in `~/Models/Speech` include the approved Piper Jenny voice and `whisper-base.en` for faster-whisper CPU INT8 (four threads). Hermes v1.0.6 TTS and STT tools both work: Piper produced a valid 22.05 kHz mono MP3 (28,543 bytes) in 2.061 s; the complete agent interaction took 21.003 s. After correcting the STT import to `speech.transcription.transcriber`, Hermes transcribed the prerecorded sample in 2.682 s. The standalone 17 December benchmark measured Piper and Whisper memory/timing, including 848 MiB peak Whisper RSS during long STT. MiniCPM5 plus speech passed a concurrent workload test: generation rate decreased 8.96%, speech sequence time increased 9.1%, minimum available RAM was about 2.20 GiB, and peak PSI was about 0.68%. This is not a Qwen4-plus-speech or imaging-plus-language pass. See [speech](docs/speech.md). Microphone capture, wake-word activation and a complete live voice loop remain untested.

## Imaging and video

Existing docs/imaging.md in archive preserve detailed reproduction commands. Native stable-diffusion.cpp FLUX.2 Klein 4B Q4_0 + Qwen3 4B Q4_K_M encoder, 9B Q4_0 + Qwen3 8B encoder, flux2 VAE. Four Euler steps cfg1, seed42, Vulkan, auto-fit on, flash attention on, VAE tiling512. 4B 1024 30.46s,1536 64.36s,2048 143.85s. 9B 1024 56.56s,1536 135.15s,2048 failed host reserve. 4B single-reference edit53.88s, dual86.63s; 9B slower and added unwanted stripes. Default 4B. RealESRGAN x4plus tile128: 1024->4096 34.94s, 2048->8192 149.57s. sd-server port1234, one pending job, residency/staging TTL60, browser UI VAE tiling must be explicitly enabled. Model switch 4B->9B->4B verified. Do not run heavy imaging concurrently with Qwen4.

Video trials Wan2.1/2.2, LingBot, HunyuanVideo1.5, LTX-2.3. LTX distilled Q2_K two-stage verified 1024x64033f,768x51265f,640x384121f at24fps, but quality not useful to user. Q3_K_S failed memory; warm DGL jobs unreliable. Defer video; do not restart research without user request.

## Next experiment and roadmap

1. Build the workload resource manager around the existing services: llama.cpp on port 8080, stable-diffusion.cpp on port 1234, and independent CPU speech tools managed through Hermes. Include process groups, cancellation/draining, readiness, bounded shutdown, orphan detection, memory monitoring and unique evidence paths. Heavy workloads remain exclusive unless that exact combination has passed an acceptance test.
2. Preserve the successful MiniCPM5-plus-speech composition. Do not generalise its pass to Qwen4 64K, vision or imaging. If Qwen4-plus-speech is required, run a separate controlled test with the watchdog unchanged.
3. Update the GTK3 launcher to current profiles only after the lifecycle contract is tested. Its Qwen3 defaults are historical; keep the native browser interfaces and local APIs.
4. Add lifecycle acceptance tests for start, ready, request, cancellation, stop, switching, orphan cleanup and memory guard behaviour. Then optimise clocks/thermals only if evidence justifies it. Do not delete model files without explicit approval.

## Evidence and limitations

Archive includes historical repository docs, available benchmark scripts and selected raw evidence. Scripts are snapshots, not newly tested in this update. Original source repository was not modified. This handover consolidates prior conversation findings; only latest research/watchdog statistics were recalculated directly from uploaded raw files in this update. Historical timings and subjective scores are retained as reported. No claims of indefinite stability, full-context stress validation, Qwen4-plus-speech coexistence, language-plus-imaging coexistence, microphone quality or a complete live voice loop. MiniCPM5-plus-speech is the one measured concurrency pass; keep its scope explicit. Preserve these distinctions when continuing.
