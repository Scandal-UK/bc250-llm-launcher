# Memory, pressure and stability

The BC-250 has one shared physical RAM pool; GPU allocations reduce the memory available to the desktop, agent and speech engines. See [hardware baseline](hardware.md).

## Key finding (December 2026)

Default llama.cpp `--cache-ram 8192` and `--ctx-checkpoints 32` are inappropriate for this workload on shared RAM. They are limits, not necessarily startup allocations. Keep ordinary prompt caching enabled. F16 64K completed six research tasks but desktop froze, swap grew ~8.87 GiB. Q8_0 alone saved roughly 1 GiB at startup but watchdog killed server during WR-02: RAM 218,171,183 MiB in consecutive samples; PSI and swap limits not breached. Disabling both additional caches with Q8_0 gave the first sustainable run. The flags are `--cache-ram 0 --ctx-checkpoints 0`; keep the ordinary prompt cache enabled. Cannot isolate which cache contributed most, and full 64K occupancy or indefinite operation is not proven.

Watchdog `~/memory-watchdog.py`: `python ~/memory-watchdog.py (pgrep -x llama-server)`; samples every second, terminates after three consecutive samples below 512 MiB available RAM, above 10% full PSI avg10, or above 2 GiB additional swap; SIGTERM then SIGKILL after 3s. The default log is `~/qwen4-memory-16k.jsonl` despite the current 64K profile; pass `--output` to select a unique filename. Preserve logs before reruns. Keep thresholds unchanged. Check `free -h`, `cat /proc/pressure/memory`, `cat /sys/class/drm/card*/device/mem_info_gtt_used`.

Start the watchdog only after identifying the intended live server PID (use a single explicit PID if more than one matches):

```fish
pgrep -a llama-server
python ~/memory-watchdog.py (pgrep -x llama-server) --output ~/qwen4-memory-64k-speech.jsonl
```

Use the existing watchdog, not a modified threshold. Use a new filename for each run. The watchdog uses a pidfd and terminates the identified server, not the entire agent process tree; cancellation and orphan cleanup are still required.

## Sustainable 64K text-only profile

Latest run was warm: outstanding Hermes requests resumed after server relaunch despite terminal closure, then full suite started. Cause of surviving requests unverified; inspect process lifecycle later. Desktop responsive throughout. `python ~/hermes-web-benchmark.py --fresh` completed all six. Raw evidence retained separately (see [evidence register](../benchmarks/evidence.md)). 2039 samples spanning 2040 seconds; available RAM 1127.90 -> 800.81 MiB, minimum 693.74; swap 1518.68 -> 1557.42 MiB (+38.73); peak full PSI 1.26%, final 0; no violations. About 4.5 min idle observation. GTT ~11.96 -> 12.08 GiB during suite (previous analysis). No further cache quantisation needed now.

A single successful run does not establish indefinite stability, full context occupancy, repeatable cold-start behaviour or safe additional workloads. PSI is a percentage of time stalled over the indicated moving window, not the percentage of used RAM. Swap already in use is not by itself proof of active thrashing; watch growth and swap-in/out rates.

```fish
free -h
cat /proc/pressure/memory
cat /sys/class/drm/card*/device/mem_info_gtt_used
vmstat 1
```

## Speech coexistence update (17 December 2026)

The original Qwen4 idle measurement (~801 MiB available) still leaves only ~289 MiB above the watchdog floor. A later MiniCPM5-plus-speech experiment passed with around 2.20 GiB minimum available RAM during concurrent generation and peak PSI around 0.68%. This pass applies only to the tested MiniCPM5 profile and speech workload. It does not change the Qwen4 safety assessment and does not validate imaging concurrency. See [speech](speech.md) and [benchmarks](benchmarks.md). Keep the watchdog active for any new combination.

Original measurements of earlier language models remain in [benchmarks](benchmarks.md); do not use those historical estimates for the new profiles.

## Imaging residency reclamation (18 December 2026)

A sequential FLUX.2 Klein 4B / MiniCPM5 lifecycle test measured the unified-memory and GTT footprint before generation, after generation, after the imaging server's 60-second residency TTL, and after the LLM was unloaded.

| Snapshot | RAM used | RAM available | Swap used | GTT used |
|---|---:|---:|---:|---:|
| Before FLUX generation | 3.3 GiB | 11 GiB | 2.9 MiB | 212,033,536 bytes |
| FLUX generation completed | 7.5 GiB | 7.3 GiB | 2.9 MiB | 4,602,937,344 bytes |
| 90 seconds after completion | 3.4 GiB | 11 GiB | 2.9 MiB | 226,713,600 bytes |
| After MiniCPM5 unload | 3.3 GiB | 11 GiB | 19 MiB | 245,194,752 bytes |

GTT returned to within approximately 15 MB of the pre-generation measurement after TTL expiry, and to within approximately 33 MB after the complete LLM load/inference/unload cycle. PSI remained zero in the captured snapshots. This is evidence of sequential resource reclamation for this tested profile, not a continuous trace or proof of concurrent workload safety. MiniCPM5 inference succeeded after imaging residency expired; the initial routed request returned a transient 503 despite a healthy child `/health` endpoint, and an immediate retry succeeded.

A single successful run does not establish indefinite stability, full context occupancy, repeatable cold-start behaviour or safe additional workloads.
