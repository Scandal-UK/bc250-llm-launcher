# Standalone image upscaling

Verified 30 November 2026 using the same native Vulkan stable-diffusion.cpp build as [imaging](imaging.md). Real-ESRGAN x4plus loads directly from the original PyTorch weights; no conversion or additional inference engine needed.

```fish
mkdir -p ~/Models/Imaging/upscale_models
curl -fL --retry 3 https://github.com/xinntao/Real-ESRGAN/releases/download/v0.1.0/RealESRGAN_x4plus.pth \
    -o ~/Models/Imaging/upscale_models/RealESRGAN_x4plus.pth
```

Run from the upstream repository root with other inference stopped:

```fish
time ./build/bin/sd-cli \
    --mode upscale \
    --upscale-model ~/Models/Imaging/upscale_models/RealESRGAN_x4plus.pth \
    --backend vulkan0 --upscale-tile-size 128 --upscale-repeats 1 \
    -i results/klein-9b-edit-green-seed42.png \
    -o results/klein-9b-edit-green-upscaled-4096-tile128.png \
    -v 2>&1 | tee results/upscale-4096-tile128.log
```

## Benchmarks

| Input → output | Tile | Count | GPU compute MB | Upscale s | Total s |
|---|---:|---:|---:|---:|---:|
| 1024² → 4096² | 128 | 100 | 416 | 31.50 | 34.94 |
| 1024² → 4096² | 256 | 25 | 2688 | 30.94 | 34.33 |
| 2048² → 8192² | 128 | 441 | 416 | 136.84 | 149.57 |

Weights 31.87 MB, F16, 23 blocks, 702 tensors, scale 4. CPU compute 0.20 MB (128) or 0.76 MB (256). Logs label buffer units MB; these are not total physical memory measurements. First two tests used the 9B green edit; third used `results/klein-4b-2048-tiled512-seed42.png`. To reproduce, change input/output paths and tile size accordingly.

Default to tile 128: tile 256 saved only 0.61s total while using 6.46 times the GPU compute buffer. Tile 512 not tested. At 8192 output (67.1 MP), compute buffer remained constant; time scaled with tile count. No output images or full memory traces were supplied for these tests, so visual fidelity and peak physical RAM are not established. Verified execution is not proof of restoration quality.

Estimated combined 1024 generation plus 4x upscale: 65.40s (4B) or 91.50s (9B); 2048 generation plus 4x upscale: 293.42s (4B). These are sums of independent runs, not measured pipelines or equivalents to native high-resolution detail.

## Integration decision

Standalone CLI is the accepted interface. Native browser generation and editing remain separate. No DGL or custom frontend required. Future GTK launcher action can select input and output files, invoke the verified command and display progress; this has not been implemented. Maximum verified input is 2048 square, output 8192 square, one repeat. Do not assume larger inputs or repeated upscaling are safe.
