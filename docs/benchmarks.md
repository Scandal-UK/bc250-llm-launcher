# Language inference baseline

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

Thinking is therefore disabled by default where supported, rather than assuming that additional reasoning always improves the answer. The comparison is based on single runs, not a controlled quality study.

## Memory and context sizing

Interactive tests used `-ngl 99`, `-fa on`, `--cache-type-k q8_0`, `--cache-type-v q8_0` and `--parallel 1`. The launcher retains these settings. Q8_0 was retained to avoid introducing further cache quantisation without a demonstrated need; Q4 cache savings were estimated but not validated.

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

See also [server stage timings](imaging-server.md) and [ESRGAN tile benchmarks](upscaling.md). Server stage sums are not full CLI wall-clock timings.
