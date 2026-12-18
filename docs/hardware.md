# Hardware baseline

Baseline recorded 29 November 2026:

- AMD BC-250, 16 GiB shared GDDR6, 40 enabled compute units and eight CPU cores, community-patched BIOS with 512 MiB graphics reservation.
- CachyOS BORE kernel `7.3.6-1.453-cachyos-bore-bc250`, Mesa RADV GFX1013, XFCE.
- Linux reports approximately 14 GiB usable RAM; GTT limit 14 GiB (`ttm.pages_limit=3670016` with 4 KiB pages).
- llama.cpp reports 14,848 MiB Vulkan memory capacity; approximately 31 GiB swap with LZ4 zswap enabled, zram disabled.

The GTT limit was initially around 7.4 GiB because the intended kernel arguments were not active in the booted entry. After rebooting with the existing Limine configuration applied, the larger limit became available. No further kernel or BIOS changes were necessary for these tests.

These are observations, not a recommended universal kernel configuration. GTT, Vulkan heaps and Linux RAM are not independent physical memory pools. Increasing an allocation limit does not increase physical RAM. Other workloads still compete for the same memory.

The initial investigation considered both a [container-based setup](https://github.com/duncandoestech/bc250-local-ai) and the more extensive [BC-250 experiments by akandr](https://github.com/akandr/bc250). Native llama.cpp with Vulkan was chosen as a middle ground: direct control of offloading, context size, cache precision and model selection without maintaining a separate runtime or container image.

The built-in browser UI and OpenAI-compatible API are sufficient for the initial application. Python/GTK3 keeps the launcher small and fits the existing XFCE desktop. Ollama and ROCm were not required for the chosen approach; this is not a claim that they are slower or unsuitable on every BC-250 configuration.

## Runtime environment (December 2026)

The baseline above is retained. The working machine uses fish, XFCE, Limine and a 2 TB NVMe. Relevant boot parameters recorded for the working configuration:

```text
ttm.pages_limit=3670016 amdgpu.sched_policy=2 amdgpu.vm_update_mode=0 amdgpu.bc250_cc_write_mode=3 amdgpu.bc250_gfx_eop_events=2 systemd.zram=0 zswap.enabled=1 zswap.max_pool_percent=25 zswap.compressor=lz4 mitigations=off amdgpu.cs_legacy_8core_metrics=1
```

These describe the local system, not recommended settings for another machine. No additional kernel, BIOS or clock tuning is planned before integration. In particular, `mitigations=off` is a recorded existing setting, not a security recommendation.

| Software | Recorded build |
|---|---|
| llama.cpp | 13005 / `0a069810e`, Vulkan RADV gfx1013 |
| stable-diffusion.cpp | master-1158-b3319c0, Vulkan0 |
| Hermes Agent | v1.0.6, custom provider `bc250`, default model `minicpm5` |
| OpenCode | 1.19.6 |

All benchmark clocks were deliberately low. Physical memory sustainability takes priority over final performance optimisation. See [memory and stability](memory.md) for watchdog and the validated 64K result.
