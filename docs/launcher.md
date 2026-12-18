# Existing GTK3 launcher

**Updated 18 December 2026.** The GTK3 application now uses the service and workload managers described below. The earlier installation and model tables in this document are historical; the current model source of truth is `~/bc250-models.ini`.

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

The November launcher baseline used llama.cpp build **12845 (b80ec40d0)**. Later versions may change command-line options, chat templates, memory usage or performance. Check `llama-server --help` when upgrading.

### Download the models

Create `~/Models` and download the following GGUF files. The links point directly to the tested quantisations; allow approximately 27 GiB of disk space for the three files.

| Model                        | GGUF file                                                                                                                            | Size (GiB) |
|------------------------------|--------------------------------------------------------------------------------------------------------------------------------------|-----------:|
| Qwen3-Coder-30B-A3B-Instruct | [UD-IQ2_M](https://huggingface.co/unsloth/Qwen3-Coder-30B-A3B-Instruct-GGUF/resolve/main/Qwen3-Coder-30B-A3B-Instruct-UD-IQ2_M.gguf) |      10.09 |
| Qwen3.6-35B-A3B              | [UD-IQ2_M](https://huggingface.co/unsloth/Qwen3.6-35B-A3B-GGUF/resolve/main/Qwen3.6-35B-A3B-UD-IQ2_M.gguf)                           |      10.72 |
| Qwen3.5-9B                   | [Q4_K_M](https://huggingface.co/unsloth/Qwen3.5-9B-GGUF/resolve/main/Qwen3.5-9B-Q4_K_M.gguf)                                         |       5.28 |

Keep the original filenames. Models are external dependencies and should not be committed to this repository. Refer to their respective model cards for licensing and usage terms.

### Install the launcher

From the root of the existing launcher repository (the two launcher files must already be present):

``` sh
mkdir -p ~/.local/bin ~/.local/lib/bc250-ai ~/.local/share/applications
cp -a bc250_ai scripts ~/.local/lib/bc250-ai/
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

When the router is stopped, choose a preset for the next start. When it is running, changing the preset unloads the current model and loads the newly selected preset in place; the router and Hermes Webapp remain running. The selector is disabled during the switch. The operation completes only after the router reports the new model as loaded and its worker health endpoint returns HTTP 200. Closing a browser tab does not stop the server; closing the launcher normally does. Startup has a 180-second timeout; shutdown allows ten seconds before forced termination.

| Model           | Intended use                        | Default context | Available contexts      | Thinking default |
|-----------------|-------------------------------------|----------------:|-------------------------|------------------|
| Qwen3-Coder-30B | Coding and TDD                      |             16K | 8K, 16K                 | Not selectable   |
| Qwen3.6-35B     | General assistance and reasoning    |             32K | 8K, 16K, 32K, 64K       | Off              |
| Qwen3.5-9B      | Lower-memory use and long documents |             32K | 8K, 16K, 32K, 64K, 128K | Off              |

### API access

| Setting | Current value |
|---|---|
| Browser | `http://127.0.0.1:8080` |
| API base URL | `http://127.0.0.1:8080/v1` |
| Binding | Loopback only |

The current router command does not configure an API key. Keep the endpoint bound to loopback; do not expose it to the network without adding and testing an authentication policy.

### Paths and configuration

| Path                                          | Purpose                                      |
|-----------------------------------------------|----------------------------------------------|
| `~/Projects/llama.cpp/build/bin/llama-server` | Inference executable                         |
| `~/Models/`                                   | GGUF files                                   |
| `~/.config/bc250-ai/api-key`                  | Persistent API key, mode 0600                |
| `~/.local/state/bc250-ai/server.log`          | Latest server output, overwritten on startup |

Paths, model definitions and memory estimates currently live in `bc250-ai.py`. Logs may contain prompts or generated content; keep logs and credentials out of Git.



## Known limitations

The launcher was syntax-checked, not fully acceptance-tested. It starts one child process, polls health, and terminates it on normal shutdown. SIGKILL and abnormal shutdown may leave processes running. Model selection is disabled only while an operation is in progress or while imaging and the router are both running; port is fixed at 8080; preferences are not persisted; each start replaces the log. Estimates cover weights and context, not system-wide physical RAM. Existing authentication and UI behaviour need regression testing after changes.

See [architecture](architecture.md) and [roadmap](roadmap.md) for the planned resource manager. No script implementation has been altered.


## Current configuration-driven launcher

The current GTK3 application discovers model presets from `~/bc250-models.ini`. It ignores the global `[*]` section as a model and reads each named preset's model path and `ctx-size`. All inference settings remain owned by llama.cpp; the launcher does not override them.

Optional display metadata can be installed with:

```fish
mkdir -p ~/.config/bc250-ai
cp config/model-metadata.example.json ~/.config/bc250-ai/models.json
```

This JSON file supplies display names, roles and recommendation markers only. It does not define model availability or inference settings. Presets absent from the metadata remain visible with a filename-derived name. MiniCPM5 is selected by default when present; otherwise the first configured preset is selected. This does not change Hermes' configured default.

### Service and workload controls

- **Start LLM** starts the llama.cpp router on loopback port 8080, then loads the currently selected preset. It reports completion only after the router reports the model as loaded and its worker health endpoint returns HTTP 200.
- Changing **Model preset** while the router is running switches models in place. Existing model residency is unloaded before the selected preset is loaded. **Load selected model** remains available for an explicit load or retry.
- Model readiness requires both the router's `loaded` status and HTTP 200 from the worker's dynamically assigned `/health` endpoint.
- **Unload model** waits for router residency to clear.
- **Start imaging** unloads language model residency before starting stable-diffusion.cpp on loopback port 1234.
- **Stop imaging** is a separate action. The launcher refuses to load a language model while the imaging server is still running, so an in-flight image job is not killed by an automatic service switch.
- LLM worker and imaging memory watchdogs are managed with their corresponding service lifecycle. Worker synchronisation runs from the GTK polling loop. Low available RAM alone does not terminate a worker: it must coincide with sustained memory pressure (full PSI above 5% or swap growth above 1 GiB). Severe full PSI above 10% or swap growth above 2 GiB remain independent termination conditions; each condition must persist for three consecutive one-second samples.
- Potentially long operations run outside the GTK event loop. Closing the window during an operation is refused; normal close performs bounded service shutdown.

The server daemons can coexist, but the launcher enforces sequential heavyweight model residency. It does not claim simultaneous imaging and language inference is safe.

### Current limitations

The launcher does not track imaging queue completion or model-specific imaging readiness; it waits for the imaging TCP listener only. It does not manage Hermes request cancellation, speech sessions, vision projector profiles or microphone capture. Browser interfaces remain native. Final acceptance testing must be run on the BC-250; passing unit tests do not establish hardware stability.
