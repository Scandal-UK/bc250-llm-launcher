# Imaging research

Baseline: 29–30 November 2026. Native stable-diffusion.cpp `master-1158-b3319c0` (commit `b3319c0`), Vulkan0 / RADV gfx1013, same BC-250 configuration as [hardware.md](hardware.md). No LLM running concurrently. Upstream: https://github.com/leejet/stable-diffusion.cpp. No modifications to third-party source or system configuration.

## Models and settings

Files under `~/Models/Imaging/FLUX2/`:

| Component | Fast profile | Quality profile |
|---|---|---|
| Diffusion | `flux-2-klein-4b-Q4_0.gguf` | `flux-2-klein-9b-Q4_0.gguf` |
| Encoder | `Qwen3-4B-Q4_K_M.gguf` | `Qwen3-8B-Q4_K_M.gguf` |
| VAE | `flux2-vae.safetensors` | Same |
| Default output | 1024×1024 | 1024×1024 |
| Verified generation ceiling | 2048×2048 | 1536×1536 |

Check model cards and licence terms before redistribution or commercial use (Klein 9B is non-commercial; 4B is Apache 2.0). Models and generated images remain external to Git. Exact original download URLs for all 4B components were not retained in this record. Known 9B sources: [diffusion](https://huggingface.co/leejet/FLUX.2-klein-9B-GGUF/resolve/main/flux-2-klein-9b-Q4_0.gguf), [encoder](https://huggingface.co/unsloth/Qwen3-8B-GGUF/resolve/main/Qwen3-8B-Q4_K_M.gguf).

Common settings: `--backend vulkan0 --auto-fit on --flash-attn on --vae-tiling --vae-tile-size 512 --cfg-scale 1.0 --sampling-method euler --steps 4`, seed 42. Use the upstream Vulkan build; check its help and build instructions when upgrading.

## Generation results

Single-run elapsed seconds; buffer sizes as reported by engine (labelled MB in logs). A dash means not recorded or not tested.

| Square resolution | 4B elapsed | 4B diffusion buffer | 9B elapsed | 9B diffusion buffer |
|---|---:|---:|---:|---:|
| 512 | 12.15 | 293 | — | — |
| 1024 | 30.46 | 849.5 | 56.56 | 1206.5 |
| 1536 | 64.36 | 2273 | 135.15 | 3614 |
| 2048 | 143.85 | — | Failed at 183.13 | 6064.5 |

4B 1024 without tiling failed during VAE allocation; tiled decoding succeeded. The tiled VAE decode buffer remained 1984 MB across successful sizes, with 9, 25 and 49 tiles at 1024, 1536 and 2048. 9B sampling took 47.57s at 1024 and 113.20s at 1536. 9B produced visually improved architectural details and reflections in the sample; this is a qualitative comparison, not a general quality ranking. Licence plate text remained imperfect.

## Reference editing

| Test (1024 output and references) | Total seconds | Sampling seconds | Diffusion buffer MB |
|---|---:|---:|---:|
| 4B single reference | 53.88 | 41.90 | 1947.5 |
| 4B two references | 86.63 | 73.05 | 3585.5 |
| 9B single reference | Pending | — | — |
| 9B two references | Pending | — | — |

4B successfully changed red paint to British racing green while retaining composition and updating reflections. Two references produced both cars in the requested positions, with minor detail inconsistencies. Reference images increase compute requirements; generation resolution limits cannot be assumed safe for editing. Two-reference VAE encoding used 848.5 MB compute buffer per encoding pass; decoding remained 1984 MB. No obvious tile seams in the inspected outputs.

## 9B 2048 failure

The engine allocated 5356.04 MB diffusion weights, 3276.68 MB encoder weights and 6064.50 MB diffusion compute buffer. Three sampling steps completed (60.46, 57.58, 59.27 seconds); idle encoder eviction was logged after step one. Step four failed in weight preparation, before VAE decoding:

```text
RAM weight capacity exceeded. Requested 0 bytes, 0 bytes available, 0 bytes resident
flux segment 1/1 (graph) failed during weight preparation
```

Source inspection of `src/model_manager.cpp:1311–1361` and `prepare_params()` around line 2230 identifies an unconditional 1 GiB host headroom check, including zero-byte requests. Linux `available_ram_bytes()` reads MemAvailable in `/proc/meminfo`. Both checks were introduced by `6cd0ef1` (DGL support #2396). The error is consistent with that reserve policy, not proof of a failed Vulkan allocation. The exact MemAvailable at the failure was not captured. Eviction may be proactive; the logged unloading does not establish the actual bytes released.

The supplied partial vmstat trace, assumed to correspond to this run, shows free RAM as low as ~151 MiB, peak swap ~2.49 GiB versus ~2.43 GiB initially, and predominantly zero swap-out after loading. This shows pressure but not sustained thrashing in the captured interval. The trace does not cover the entire run or record PSI. Filtered dmesg showed only earlier display initialization errors, no matching runtime OOM or TTM failure.

Decision: retain 1536 as the verified 9B generation ceiling. Do not patch the engine, lower its hard-coded reserve, or change BIOS, kernel, GTT or swap. Revisit with a later upstream build or supported runtime options if useful. Reducing VAE tiles cannot address this particular failure.

## Reproduction

Run from `~/Projects/stable-diffusion.cpp` with the LLM stopped. Create `results/` first. For the generation baseline:

```fish
mkdir -p results
time ./build/bin/sd-cli \
    --diffusion-model ~/Models/Imaging/FLUX2/flux-2-klein-4b-Q4_0.gguf \
    --llm ~/Models/Imaging/FLUX2/Qwen3-4B-Q4_K_M.gguf \
    --vae ~/Models/Imaging/FLUX2/flux2-vae.safetensors \
    --backend vulkan0 --auto-fit on --flash-attn on \
    --vae-tiling --vae-tile-size 512 --cfg-scale 1.0 \
    --sampling-method euler --steps 4 -W 1024 -H 1024 -s 42 \
    -p "A photorealistic red classic British Mini parked on a cobbled street in Bath, Somerset, surrounded by historic honey-coloured Georgian buildings, wet pavement reflecting warm afternoon sunlight, detailed professional automotive photography" \
    -o results/klein-4b-1024-tiled512-seed42.png -v 2>&1 | tee results/klein-4b-1024-tiled512-seed42.log
```

For the pending 9B editing test:

```fish
time ./build/bin/sd-cli \
    --diffusion-model ~/Models/Imaging/FLUX2/flux-2-klein-9b-Q4_0.gguf \
    --llm ~/Models/Imaging/FLUX2/Qwen3-8B-Q4_K_M.gguf \
    --vae ~/Models/Imaging/FLUX2/flux2-vae.safetensors \
    --backend vulkan0 --auto-fit on --flash-attn on \
    --vae-tiling --vae-tile-size 512 --cfg-scale 1.0 \
    --sampling-method euler --steps 4 -W 1024 -H 1024 -s 42 \
    --ref-image results/klein-4b-1024-tiled512-seed42.png \
    -p "Change the red Mini's paintwork to deep British racing green. Preserve the original vehicle geometry, chrome trim, wheels, background, camera angle, lighting and composition. Update the reflections on the wet cobblestones to match the new paint colour." \
    -o results/klein-9b-edit-green-seed42.png -v 2>&1 | tee results/klein-9b-edit-green-seed42.log
```

For the two-reference baseline use the red source and `results/klein-4b-edit-green-seed42.png` as repeated `--ref-image` arguments, with prompt: “Create a single photorealistic photograph featuring both classic Minis from the reference images, parked side by side on the same cobbled street. The red Mini is on the left and the British racing green Mini is on the right. Preserve their individual colours, vehicle details and the warm afternoon lighting.”

Monitor in separate terminals:

```fish
vmstat 1
watch -n 1 'free -h; cat /proc/pressure/memory; cat /sys/class/drm/card*/device/mem_info_gtt_used'
```

Record engine revision, exact filenames, seed, elapsed time, sampling time, compute buffers, memory pressure and visual observations. Stop if desktop becomes unresponsive or sustained swapping occurs.

## Imaging-server residency and LLM hand-off (18 December 2026)

A native `sd-server` lifecycle test verified that FLUX.2 Klein 4B can be selected per generation request, generate successfully, and release its model residency after the configured 60-second TTL. The test used the clean-start five-terminal arrangement, with the imaging server on `127.0.0.1:1234` and the llama.cpp router on `127.0.0.1:8080`. The server was configured with `--weight-residency-ttl 60 --weight-staging-ttl 60 --max-pending-jobs 1`; no model was preloaded at startup.

The test submitted `flux2-klein-4b` through the native `/sdcpp/v1/img_gen` endpoint with a 1024×1024 output, seed 42, four Euler steps, CFG 1.0 and tiled VAE decoding (512×512 tiles, 0.5 overlap). The job returned HTTP 202 and completed successfully. The first generation had already completed before the measured clean baseline below; the second generation was the cross-workload test.

### Measured cross-workload lifecycle

| Snapshot | RAM used | RAM available | Swap used | GTT used |
|---|---:|---:|---:|---:|
| Before second FLUX generation | 3.3 GiB | 11 GiB | 2.9 MiB | 212,033,536 bytes |
| FLUX generation completed | 7.5 GiB | 7.3 GiB | 2.9 MiB | 4,602,937,344 bytes |
| 90 seconds after completion | 3.4 GiB | 11 GiB | 2.9 MiB | 226,713,600 bytes |
| After MiniCPM5 unload | 3.3 GiB | 11 GiB | 19 MiB | 245,194,752 bytes |

After the 90-second wait (60-second residency TTL plus margin), GTT usage fell by approximately 4.38 GB from the post-generation snapshot and returned to within 15 MB of the pre-generation value. RAM use also returned close to baseline. PSI remained at zero in the recorded snapshots. The final MiniCPM5 unload returned GTT to approximately 33 MB above the initial baseline; swap increased by only about 16 MiB over the run. These are point-in-time observations, not a continuous memory trace.

### LLM hand-off and readiness findings

MiniCPM5 was explicitly loaded through the router's `/models/load`, completed a chat request (`LLM_OK`), and unloaded successfully through `/models/unload?wait=1`. It was then loaded again after FLUX residency had expired; the router completion initially returned HTTP 503, but the child server health endpoint returned HTTP 200 and an immediate retry through the router completed successfully. The final unload returned `{"success":true}`.

The test exposed two important API behaviours:

- `/models/load` is asynchronous. The router's `/v1/models` entry can report `status.value = "loaded"` and expose a child `--port` before the child is ready to accept requests. Do not use the router's model-list status alone as the readiness gate.
- A second `/models/load` for an already-running model returns HTTP 400 with `model is already running`. Treat this as an already-running state, not as a reason to start another child or fail the entire lifecycle sequence.

For a reliable readiness gate, obtain the dynamic child port from the matching model entry in `/v1/models` (the port is the value following `--port` in `status.args`), poll `http://127.0.0.1:<port>/health` until it returns HTTP 200, then submit the chat completion through the router. The first startup attempt logged `Could not establish connection` while the child was still initialising; after the child reached `model loaded` and `listening`, its health check and routed completion succeeded. The later transient 503, despite a healthy child, shows that the router request should also be retried with a bounded policy rather than assuming a single successful health probe guarantees the first proxied request will succeed. The precise cause of that 503 was not isolated.

The successful FLUX-after-MiniCPM5-unload and MiniCPM5-after-FLUX-TTL sequence demonstrates sequential resource hand-off on this configuration. It does **not** demonstrate simultaneous language-plus-imaging coexistence, indefinite stability, or a general resource supervisor. No third-party source, system configuration or server startup command was changed.

### Monitoring

Use the shared-memory measurements appropriate to the BC-250; it has one unified physical memory pool, not separate additive system RAM and discrete VRAM pools:

```fish
free -h
cat /proc/pressure/memory
cat /sys/class/drm/card*/device/mem_info_gtt_used
```

The existing monitor remains suitable:

```fish
watch -n 1 'free -h; cat /proc/pressure/memory; cat /sys/class/drm/card*/device/mem_info_gtt_used'
```

### Next steps

9B editing and dedicated upscaling remain separate research items. The sd-server API and sequential residency hand-off are now verified for the tested FLUX 4B / MiniCPM5 path. Add lifecycle orchestration and acceptance tests to the launcher before claiming automated workload management. No imaging functionality has yet been added to the GTK launcher. Voice remains last priority.
