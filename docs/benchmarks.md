# Benchmark results

## Current language benchmark and model selection (December 2026)

| Model | Weight file size GiB | pp512 t/s | tg128 t/s |
|---|---:|---:|---:|
| Qwen3.5 9B Q4_K_M | 5.28 | 551.52 | 58.44 |
| Qwen3-Coder 30B A3B UD-IQ2_M | 10.09 | 771.13 | 119.53 |
| Qwen3.6 35B A3B UD-IQ2_M | 10.72 | 796.15 | 101.01 |
| GPT-OSS 20B MXFP4 | 11.27 | 986.04 | 112.15 |
| Qwen3.8 27B IQ3_S | 11.20 | 167.07 | 21.26 |
| Qwen4 35B A3B UD-IQ2_XXS (lazy) | 21.78 disk | 632.29 | 68.24 |

Bench `./build/bin/llama-bench -m <file> -ngl 99 -fa 1 -p 512 -n 128 -r 5` (add `--lazy-mode on` for Qwen4). See [profiles](language-server.md) for model-specific runtime settings. GP tests: original Qwen3.5 8/8 complete, original GPTOSS 7/8, Qwen Heretic 7/8, GPTOSS Heretic 6/8; all ten factual checks correct. No compelling factual improvement; quantisation and single runs confound comparison.

## Agentic coding and engineering

AE01 CRC32, AE02 fixed-point reverse engineering, AE03 .NET expiring cache TDD, AE04 repair stale eviction race. Qwen4 scores 100/100/80/90 =92.5 mean, GPTOSS 99/97/27/20 =60.75. Coder 100/86/provisional55, stopped by user. Scores subjective; independent acceptance tests are stronger evidence. Qwen4 AE03 30 own tests passed but deterministic stale deletion regression failed; AE04 31 own and 13 independent passed, fix uses global lock and record equality, not ideal. AE03 peak memory very high under old caching. Rerun only if useful, not automatically.

Important engineering oracle: stale eviction must remove only the observed entry, not a fresh replacement; immutable reference identity and conditional ConcurrentDictionary removal preferred. TimeProvider fake package Microsoft.Extensions.TimeProvider.Testing, namespace Microsoft.Extensions.Time.Testing. RE01 reflected CRC32 polynomial EDB88320, empty 0, 123456789 CBF43926. RE02 masked I/O polling detects change relative to pre-write baseline, not confirmation of target. RE03 signed 32x32 product, bits47:16 wrap to signed32, widened addition then clamp signed16; test vectors outputs 32767,-1,32767,-32768,0,0. Qwen4 standalone RE03 low 94, high82; RE02 high95, RE01 high78, CS01 high68 (static subjective).

The scores are recorded subjective assessments, not pass percentages. Qwen4 AE04 required a continuation; distinguish completion in one turn from eventual success. GPT-OSS AE03 passed six own tests but independent acceptance failed to compile because its added TimeProvider conflicted with System.TimeProvider. Its expired-key deletion was unconditional. Qwen4 AE04 passed both suites; the repair uses a global entry gate and equality, which should not be assumed the ideal design. The independent tests are stronger evidence than task narration.

## Hermes web research suite

| Case | Seconds | Output tokens | Calls | Errors |
|---|---:|---:|---:|---:|
| WR-01 Python release | 43.00 | 1064 | 2 | 0 |
| WR-02 PEP750 | 220.16 | 5718 | 7 | 2 |
| WR-03 PEP758 | 80.28 | 2495 | 3 | 0 |
| WR-04 z486 releases | 166.30 | 3442 | 3 | 0 |
| WR-05 false GIL claim | 431.65 | 8053 | 16 | 1 |
| WR-06 Venus phosphine | 603.73 | 8512 | 11 | 0 |
| Total | 1545.11 | 29284 | 42 | 3 |

Final warm Q8 run with host prompt cache and context checkpoints disabled: all exit codes zero; 644540 input tokens, 186030 cache reads (28.9%). Original F16 1417.03s, 34789 output, 74.8% cache reads. Different tool paths and warm start confound speed comparison. Answers broadly satisfactory on recorded evidence; not independently live-verified. Exit zero is not a guarantee of factual correctness.

See [memory](memory.md) for the pressure trace and the limitations of comparing warm runs. Raw evidence is retained separately in the [evidence register](../benchmarks/evidence.md).

## MiniCPM5 and speech concurrency (17 December 2026)

A paired run compared the same 3,072-token MiniCPM5 generation with and without the speech workload. Generation rate changed from 125.91 to 114.63 tokens/s (−8.96%). The speech task sequence increased from 21.39 to 23.33 seconds (+9.1%). During the combined run, available RAM reached approximately 2.20 GiB, peak memory PSI was approximately 0.68%, and swap growth was approximately 542 MiB. The speech-only/concurrent measurements recorded around 2.39 GiB minimum available RAM, about 850 MiB speech RSS, approximately 195 MiB swap growth and 0.45% peak PSI.

This is a workload-specific successful coexistence test, not evidence that Qwen4 64K, vision or FLUX generation can safely run with speech. Keep the memory watchdog active. See [speech](speech.md) for the engine timings and [evidence register](../benchmarks/evidence.md) for raw files.

## MiniCPM5 agent checks (17 December 2026)

The tested model was MiniCPM5-15B-A2.5B Q4_K_M (`b13368-7b923e60a`, alias `minicpm5`). Hermes agent checks HA-02, HA-06 and HA-07 each exited successfully and passed their recorded assertions (14.96 s, 9.75 s and 12.05 s respectively). Three selected web-research cases (WR-02, WR-03 and WR-06) completed with exit code zero and retrieved source URLs. WR-03 and WR-06 each recorded one reported tool error; automated checks explicitly require manual evidence review. These are targeted smoke/evaluation cases, not a replacement for the six-case Qwen4 WR suite or a complete accuracy comparison.

Raw outputs: `evidence/HA-minicpm5.json` and `evidence/WR-minicpm5.json`. The MiniCPM5 speech concurrency comparison is recorded above.

## Historical initial inference baseline (29 November 2026)

All three models were benchmarked using the same native Vulkan build and settings:

``` sh
cd ~/Projects/llama.cpp
./build/bin/llama-bench -m ~/Models/Qwen3.5-9B-Q4_K_M.gguf -ngl 99 -fa 1 -p 512 -n 128 -r 5
```

Repeat with each model filename. Results are tokens per second, mean ± reported standard deviation over five repetitions.

| Model                    | Prompt processing (pp512) | Generation (tg128) |
|--------------------------|--------------------------:|-------------------:|
| Qwen3.5-9B Q4_K_M        |             551.52 ± 1.48 |       58.44 ± 0.12 |
| Qwen3-Coder-30B UD-IQ2_M |             771.13 ± 4.37 |      119.53 ± 0.18 |
| Qwen3.6-35B UD-IQ2_M     |             796.15 ± 4.77 |      101.01 ± 0.29 |

The larger mixture-of-experts models generated tokens faster than the smaller dense model on this hardware. Total parameter count alone is not a reliable indicator of inference speed. These are short-context benchmarks, not sustained generation rates at maximum context occupancy. Benchmark cache settings were not explicitly overridden; the interactive server tests below used Q8_0 caches.

### Interactive tests and model selection

The coding prompt asked for the smallest meaningful failing C# unit test for a generic thread-safe cache, using xUnit, FluentAssertions and TimeProvider, with no implementation before the test. The general reasoning prompt asked the model to explain why the BC-250's shared RAM, VRAM and GTT cannot be added together as independent memory pools.

Qwen3-Coder was preferred for the initial coding task and delivered the highest measured generation throughput. Qwen3.6 was selected for general use because it produced a more comprehensive technical explanation. Qwen3.5 remains useful when other desktop applications need more memory, or a larger context is required. These are qualitative observations from a small set of prompts, not a comprehensive accuracy benchmark.

| Interactive test                | Prompt tokens | Generated tokens | Generation t/s | Total time |
|---------------------------------|--------------:|-----------------:|---------------:|-----------:|
| 9B, 128K, thinking on, coding   |           144 |            6,504 |          52.06 |   125.39 s |
| 9B, 128K, thinking off, coding  |           140 |              422 |          53.49 |     8.32 s |
| 35B, 32K, thinking off, general |           189 |            1,949 |          89.31 |    22.33 s |

Disabling thinking reduced the 9B response time by approximately 15 times in this test. Its reasoning trace repeatedly reconsidered the same decisions. Both answers still contained C# errors (invalid TimeProvider construction and flawed cache assertions/contracts). The 35B general answer was useful but also contained simplifications about GTT, swap and GPU contention. Generated code and technical claims still need review.

Thinking was disabled by default in the initial launcher where supported. The later Qwen4 agent profile uses low reasoning. The comparison is based on single runs, not a controlled quality study.

## Memory and context sizing

Interactive tests used `-ngl 99`, `-fa on`, `--cache-type-k q8_0`, `--cache-type-v q8_0` and `--parallel 1`. The then-current launcher retained these settings. Q8_0 was retained to avoid introducing further cache quantisation without a demonstrated need; Q4 cache savings were estimated but not validated.

Measured llama.cpp shutdown allocations (MiB):

| Model / context | GPU weights | GPU context | GPU compute | Host total | Combined |
|-----------------|------------:|------------:|------------:|-----------:|---------:|
| Coder 8K        |      10,162 |         411 |          92 |        190 | 10,855\* |
| 35B 32K         |      10,644 |         405 |         104 |        381 |   11,535 |
| 35B 64K         |      10,644 |         745 |         136 |        413 |   11,938 |
| 9B 8K           |       4,861 |         188 |         112 |        585 |    5,746 |
| 9B 128K         |       4,861 |       2,228 |         232 |        705 |    8,026 |

\*Sum of recorded component values; the original Coder GPU aggregate was reported as 10,666 MiB, a 1 MiB rounding discrepancy. All figures exclude unaccounted allocations and other desktop usage.

The hybrid attention models have a relatively small per-token context cost. From the measured endpoints, the estimated scaling is 10.625 KiB/token for Qwen3.6 and 17 KiB/token for Qwen3.5, plus fixed overhead. Coder's estimate is extrapolated from its 8K measurement. The launcher estimates weights plus context only; it is not a guarantee of available physical RAM.

The Coder 16K session left about 1 GiB available RAM. Qwen3.6 at 32K left between 485 and 922 MiB across two sessions; at 64K it left 458 MiB. Swap usage was around 1.6–1.7 GiB for the larger models. Recent memory PSI was near zero in the sampled steady-state sessions, but this does not guarantee responsiveness under concurrent load. The 9B at 8K left about 4.4 GiB available RAM; 128K physical headroom was not recorded.

Use the following to observe memory pressure and swapping during inference:

``` sh
watch -n 1 'cat /proc/pressure/memory; free -h'
vmstat 1
```

A configured 128K context is not the same as a populated 128K context. Large prompt ingestion, sustained generation with a full cache and simultaneous IDE/browser workloads remain to be tested. The 32K default for the 9B model is a projected compromise, not a separately benchmarked profile.

## Repeating the baseline

When updating llama.cpp or adding a model:

1.  Record the build revision, driver/kernel version, model filename and quantisation.
2.  Repeat the short-context benchmark with the same parameters.
3.  Test a representative interactive prompt, recording prompt and generation timings separately.
4.  Compare shutdown memory allocations and physical memory pressure at the intended context sizes.
5.  Update `MODELS` and the baseline in this README only when the evidence supports the change.
6.  Check the browser UI, API authentication, model switching and shutdown behaviour.

The initial launcher has been syntax-checked but has not yet completed acceptance testing on the target desktop. Normal shutdown is implemented; abrupt termination of the launcher (for example SIGKILL) is not guaranteed to clean up the child server. The port is fixed at 8080, and model selection is locked while the server is running. Preferences are not persisted. The log is replaced on each start.

Potential improvements include persistent preferences, configurable paths and port, live memory monitoring, automated lifecycle tests, IDE-specific setup instructions and full-context benchmarks. Keep the launcher independent of model downloads and system-level GPU tuning.

## Imaging benchmarks

See [imaging findings](imaging.md) for fixed-seed generation and reference editing results, buffer sizes and the failed 2048 test. These are single-run wall-clock measurements, not repeated statistical benchmarks.
