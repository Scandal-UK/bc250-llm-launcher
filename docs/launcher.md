# Existing GTK3 launcher

**Historical implementation guide (29–30 November 2026).** These are the existing launcher defaults, not the current recommended model roster. The original Python and desktop files are not changed by this documentation update. Do not download old models merely to reproduce these defaults; see [model selection](model-capabilities.md) and [current manual server profiles](language-server.md). The next implementation will bring the launcher into line with these findings.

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



## Known limitations

The launcher was syntax-checked, not fully acceptance-tested. It starts one child process, polls health, and terminates it on normal shutdown. SIGKILL and abnormal shutdown may leave processes running. Model selection is locked while running; port is fixed at 8080; preferences are not persisted; each start replaces the log. Estimates cover weights and context, not system-wide physical RAM. Existing authentication and UI behaviour need regression testing after changes.

See [architecture](architecture.md) and [roadmap](roadmap.md) for the planned resource manager. No script implementation has been altered.
