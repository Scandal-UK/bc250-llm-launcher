# Native imaging server

Verified 30 November 2026 on stable-diffusion.cpp `master-1158-b3319c0`, Vulkan0 / RADV gfx1013. No upstream source changes. Run from the upstream repository root.

## Build the embedded frontend

The original Vulkan build lacked the frontend because pnpm was missing. On CachyOS, install pnpm through pacman rather than a global npm installation. Node 26.13.1 and system pnpm 12.23.0 were used; the project declares pnpm 10.15.1. With the existing Vulkan build configured:

```fish
sudo pacman -S --needed pnpm
git submodule update --init examples/server/frontend
cmake -S . -B build -DSD_SERVER_BUILD_FRONTEND=ON -DSD_VULKAN=ON
cmake --build build --config Release --target sd-server -j 6
```

Check `PNPM_EXECUTABLE` in `build/CMakeCache.txt`, generated `examples/server/frontend/dist/gen_index_html.h`, and `HAVE_INDEX_HTML` in the server target flags. If the browser only displays “Stable Diffusion Server is running”, check `pgrep -a sd-server` and `ss -ltnp 'sport = :1234'`. Our rebuilt executable was correct but an old process still served the port; `/proc/<pid>/exe` showed `(deleted)`. Stop the old process normally before restarting. No clean rebuild was necessary.

## Model layout

```text
~/Models/Imaging/
  diffusion_models/
    flux-2-klein-4b-Q4_0.gguf
    flux-2-klein-9b-Q4_0.gguf
  text_encoders/
    Qwen3-4B-Q4_K_M.gguf
    Qwen3-8B-Q4_K_M.gguf
  vae/flux2-vae.safetensors
  upscale_models/RealESRGAN_x4plus.pth
  recipes/
    flux2-klein-4b.json
    flux2-klein-9b.json
```

Copy the two [recipe overrides](../recipes/) into the model root's `recipes/` directory. They retain upstream recipe IDs and schema, adding component defaults via `models`. Select the user recipe and enable Apply recipe defaults. Refresh files & recipes after changes. No model files belong in Git.

## Start

```fish
cd ~/Projects/stable-diffusion.cpp
mkdir -p results/server
./build/bin/sd-server \
    --model-dir ~/Models/Imaging \
    --hires-upscalers-dir ~/Models/Imaging/upscale_models \
    --backend vulkan0 --auto-fit on --flash-attn on \
    --vae-tiling --vae-tile-size 512 \
    --upscale-tile-size 128 --upscale-repeats 1 \
    --weight-residency-ttl 60 --weight-staging-ttl 60 \
    --max-pending-jobs 1 --listen-ip 127.0.0.1 --listen-port 1234 \
    --output-dir results/server -v
```

Open http://127.0.0.1:1234. No explicit startup model is required. In Settings enable VAE tiling, width/height 512 pixels, overlap 0.5. This persisted across recipe changes and hard refresh; browser restart persistence was not tested. Recipe defaults do not support `vae_tiling_params`. The browser can override startup generation defaults: without manually enabling tiling, 1024 generation failed at VAE decode with `Failed to allocate pinned memory`, and the desktop became less responsive. Restart after such a failure. Keep the startup tiling flags for clients omitting those parameters.

Loopback only; the tested imaging server has no API key. API authentication and external clients are not yet acceptance tested. Upstream supports `--api-key-file`; do not expose the unauthenticated server to a network.

## Generation and switching results

All at 1024 square, four Euler steps, CFG 1, 512 VAE tiles. Standard Mini prompt, seed 42 intended. Seconds are logged stage sums, not browser end-to-end latency; loading is included in each stage.

| Run | Conditioning | Sampling | Decode | Stage sum |
|---|---:|---:|---:|---:|
| 4B cold | 3.040 | 20.45 | 6.01 | 29.50 |
| 4B after idle | 2.926 | 19.07 | 6.02 | 28.016 |
| 4B warm | Cache hit | 17.30 | 5.60 | 22.90 |
| 4B before switch | 1.438 | 18.12 | 5.82 | 25.378 |
| Switch to 9B | 5.325 | 52.62 | 5.60 | 63.545 |
| Return to 4B | Cache hit | 21.65 | 5.60 | 27.25 |

Both switches logged `DGL unloaded idle denoiser`; shared VAE weights were not reloaded, and returning to 4B hit the conditioning cache. No restart was needed. Idle unloading of three components was also logged after the 60-second timeout. One idle snapshot showed 10 GiB available RAM, 2.1 MiB swap, zero recent PSI and 214.1 MiB system-wide GTT usage; no matching pre-run baseline. Peak physical memory during switching was not recorded. Keep active language and imaging workloads separate.

## Reference editing acceptance

Use Reference inputs, not Init. See [prompts](imaging.md). 4B tested with one 1536-square source and two 1024-square sources, output 1024 square.

| Stage | Single CLI | Single UI | Dual CLI | Dual UI |
|---|---:|---:|---:|---:|
| Reference encode total (s) | — | — | 5.35 | 5.40 |
| Sampling (s) | 41.90 | 42.27 | 73.05 | 73.56 |
| Decode (s) | 5.87 | 6.07 | 5.79 | 6.00 |
| Diffusion buffer (MB) | 1947.5 | 1947.5 | 3585.5 | 3585.5 |
| Decode buffer (MB) | 1984 | 1984 | 1984 | 1984 |

Dual UI conditioning 2.388s; total logged stages 87.348s. Dual reference encoding used 848.5 MB per pass. Sampling differences under 1%; single reference size differed, and internal resizing is inferred from matching buffers, not directly logged. Dual output visually met colour, placement and lighting instructions; plate text imperfect. No visible tiling seams. 9B editing verified separately through CLI, not repeated in UI.

## Scope

Native Web UI is accepted for generation, reference editing, model selection, caching and eviction. Standalone browser upscaling was not found; the documented DGL editor was not exposed in the installed UI. Neither is required. Use the [verified CLI workflow](upscaling.md). No custom frontend or DGL scripts planned. Launcher integration, API authentication and concurrent workload testing remain pending.
