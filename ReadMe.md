# BC-250 Local AI

A small GTK3 launcher for running local language models on the AMD BC-250 using llama.cpp and Vulkan. Developed on CachyOS with XFCE, primarily for software development and general-purpose assistance.

The aim is to make local AI practical on a machine that is also used as a desktop workstation and for gaming. Models are loaded on demand, one at a time, without a container, additional inference framework or permanently running server.

## Imaging research (not yet integrated)

Native stable-diffusion.cpp Vulkan tests validate FLUX.2 Klein 4B and 9B generation and reference editing. Default to 4B at 1024×1024; verified generation ceilings are 2048×2048 (4B) and 1536×1536 (9B). The native Web UI supports generation, editing and dynamic model switching with automatic component eviction and idle unloading. Standalone Real-ESRGAN x4plus upscaling is verified through 8192×8192 using the CLI. No custom imaging frontend, DGL workflow or third-party patches are required. Imaging is not yet integrated into the GTK launcher.

- [Imaging findings and reproduction commands](docs/imaging.md)
- [Native imaging server setup](docs/imaging-server.md)
- [Standalone upscaling](docs/upscaling.md)
- [Research index](docs/index.md)

## Features

- Model and context selection with model-specific defaults.
- Optional thinking mode for supported models.
- Estimated model weights and context memory before launch.
- Automatic browser launch once llama-server reports ready.
- Local OpenAI-compatible API with a persistent, randomly generated API key.
- Explicit start/stop controls, server log access and shutdown when the launcher closes normally.

## Requirements

- Linux (developed on CachyOS, XFCE).
- Python 3, PyGObject and GTK3.
- Working Vulkan driver (Mesa RADV on the BC-250).
- A Vulkan-enabled build of llama.cpp and the GGUF models listed below.

The launcher is not tied to the BC-250 at the API level, but its memory estimates and model defaults are specific to the tested hardware and quantisations.

## Installation

Install the dependencies on CachyOS or Arch Linux:

``` sh
sudo pacman -S --needed python python-gobject gtk3
```

### Build llama.cpp

If not already installed:

``` sh
sudo pacman -S --needed git base-devel cmake vulkan-headers vulkan-icd-loader shaderc spirv-headers
mkdir -p ~/Projects
cd ~/Projects
git clone --recurse-submodules https://github.com/ggml-org/llama.cpp.git
cd llama.cpp
cmake -B build -DGGML_VULKAN=ON -DCMAKE_BUILD_TYPE=Release
cmake --build build --config Release -j 6
./build/bin/llama-cli --list-devices
```

The baseline used for testing was llama.cpp build **12845 (b80ec40d0)**. Later versions may change command-line options, chat templates, memory usage or performance. Check `llama-server --help` when upgrading.

### Download the models

Create `~/Models` and download the following GGUF files. The links point directly to the tested quantisations; allow approximately 27 GiB of disk space for the three files.

| Model                        | GGUF file                                                                                                                            | Size (GiB) |
|------------------------------|--------------------------------------------------------------------------------------------------------------------------------------|-----------:|
| Qwen3-Coder-30B-A3B-Instruct | [UD-IQ2_M](https://huggingface.co/unsloth/Qwen3-Coder-30B-A3B-Instruct-GGUF/resolve/main/Qwen3-Coder-30B-A3B-Instruct-UD-IQ2_M.gguf) |      10.09 |
| Qwen3.6-35B-A3B              | [UD-IQ2_M](https://huggingface.co/unsloth/Qwen3.6-35B-A3B-GGUF/resolve/main/Qwen3.6-35B-A3B-UD-IQ2_M.gguf)                           |      10.72 |
| Qwen3.5-9B                   | [Q4_K_M](https://huggingface.co/unsloth/Qwen3.5-9B-GGUF/resolve/main/Qwen3.5-9B-Q4_K_M.gguf)                                         |       5.28 |

Keep the original filenames. Models are external dependencies and should not be committed to this repository. Refer to their respective model cards for licensing and usage terms.

### Install the launcher

From the root of this repository:

``` sh
mkdir -p ~/.local/bin ~/.local/share/applications
install -m 755 bc250-ai.py ~/.local/bin/bc250-ai.py
install -m 644 bc250-ai.desktop ~/.local/share/applications/bc250-ai.desktop
```

For the first run, use a terminal to make any startup errors visible:

``` sh
python ~/.local/bin/bc250-ai.py
```

The launcher should also appear as **BC-250 Local AI** in the desktop application menu. No root access is required to run it.

## Usage

Select a model, context capacity and thinking mode, then press **Start**. The launcher polls `/health` and opens the default browser when the server is ready, if requested. **Open chat** reopens the interface; **Log** opens the latest server log.

To change models, stop the current server before selecting another. Closing a browser tab does not stop the server; closing the launcher normally does. Startup has a 180-second timeout; shutdown allows ten seconds before forced termination.

| Model           | Intended use                        | Default context | Available contexts      | Thinking default |
|-----------------|-------------------------------------|----------------:|-------------------------|------------------|
| Qwen3-Coder-30B | Coding and TDD                      |             16K | 8K, 16K                 | Not selectable   |
| Qwen3.6-35B     | General assistance and reasoning    |             32K | 8K, 16K, 32K, 64K       | Off              |
| Qwen3.5-9B      | Lower-memory use and long documents |             32K | 8K, 16K, 32K, 64K, 128K | Off              |

### API access

| Setting        | Value                                |
|----------------|--------------------------------------|
| Browser        | `http://127.0.0.1:8080`              |
| API base URL   | `http://127.0.0.1:8080/v1`           |
| Authentication | Bearer API key (Copy API key button) |

Use an OpenAI-compatible client and obtain the current model identifier from `/v1/models` if required. The server binds to loopback only. Browser authentication and specific IDE extensions still require acceptance testing. Do not expose this endpoint to the network without reviewing its security configuration.

### Paths and configuration

| Path                                          | Purpose                                      |
|-----------------------------------------------|----------------------------------------------|
| `~/Projects/llama.cpp/build/bin/llama-server` | Inference executable                         |
| `~/Models/`                                   | GGUF files                                   |
| `~/.config/bc250-ai/api-key`                  | Persistent API key, mode 0600                |
| `~/.local/state/bc250-ai/server.log`          | Latest server output, overwritten on startup |

Paths, model definitions and memory estimates currently live in `bc250-ai.py`. Logs may contain prompts or generated content; keep logs and credentials out of Git.

## Why native llama.cpp?

The initial investigation considered both a [container-based setup](https://github.com/duncandoestech/bc250-local-ai) and the more extensive [BC-250 experiments by akandr](https://github.com/akandr/bc250). Native llama.cpp with Vulkan was chosen as a middle ground: direct control of offloading, context size, cache precision and model selection without maintaining a separate runtime or container image.

The built-in browser UI and OpenAI-compatible API are sufficient for the initial application. Python/GTK3 keeps the launcher small and fits the existing XFCE desktop. Ollama and ROCm were not required for the chosen approach; this is not a claim that they are slower or unsuitable on every BC-250 configuration.

## Test environment

Baseline recorded 29 November 2026:

- AMD BC-250, 16 GiB shared GDDR6, 40 enabled compute units and eight CPU cores, community-patched BIOS with 512 MiB graphics reservation.
- CachyOS BORE kernel `7.3.6-1.453-cachyos-bore-bc250`, Mesa RADV GFX1013, XFCE.
- Linux reports approximately 14 GiB usable RAM; GTT limit 14 GiB (`ttm.pages_limit=3670016` with 4 KiB pages).
- llama.cpp reports 14,848 MiB Vulkan memory capacity; approximately 31 GiB swap with LZ4 zswap enabled, zram disabled.

The GTT limit was initially around 7.4 GiB because the intended kernel arguments were not active in the booted entry. After rebooting with the existing Limine configuration applied, the larger limit became available. No further kernel or BIOS changes were necessary for these tests.

These are observations, not a recommended universal kernel configuration. GTT, Vulkan heaps and Linux RAM are not independent physical memory pools. Increasing an allocation limit does not increase physical RAM. Other workloads still compete for the same memory.

## Benchmark baseline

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

## Maintenance and validation

When updating llama.cpp or adding a model:

1.  Record the build revision, driver/kernel version, model filename and quantisation.
2.  Repeat the short-context benchmark with the same parameters.
3.  Test a representative interactive prompt, recording prompt and generation timings separately.
4.  Compare shutdown memory allocations and physical memory pressure at the intended context sizes.
5.  Update `MODELS` and the baseline in this README only when the evidence supports the change.
6.  Check the browser UI, API authentication, model switching and shutdown behaviour.

The initial launcher has been syntax-checked but has not yet completed acceptance testing on the target desktop. Normal shutdown is implemented; abrupt termination of the launcher (for example SIGKILL) is not guaranteed to clean up the child server. The port is fixed at 8080, and model selection is locked while the server is running. Preferences are not persisted. The log is replaced on each start.

Potential improvements include persistent preferences, configurable paths and port, live memory monitoring, automated lifecycle tests, IDE-specific setup instructions and full-context benchmarks. Keep the launcher independent of model downloads and system-level GPU tuning.

## References

- [llama.cpp](https://github.com/ggml-org/llama.cpp)
- [BC-250 local AI container approach](https://github.com/duncandoestech/bc250-local-ai)
- [BC-250 experiments and benchmarks](https://github.com/akandr/bc250)

The launcher is a separate project from the above repositories. No licence has been selected for the launcher yet; choose one before publishing if redistribution or contributions are intended.
