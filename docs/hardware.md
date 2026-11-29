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
