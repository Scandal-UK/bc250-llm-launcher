# Roadmap

| Phase | Work | Status |
|---|---|---|
| 1 | Language and coding launcher | Configurations accepted; GUI acceptance pending |
| 2 | Image generation and editing | Planned: stable-diffusion.cpp, FLUX.2 Klein 4B/9B, Z-Image Turbo, SDXL candidate |
| 3 | Upscaling and restoration | Planned: ESRGAN, tiled processing |
| 4 | Multimodal understanding | Planned: matching Qwen vision projectors |
| 5 | Document and repository search | Planned: embeddings and retrieval |
| 6 | Video generation | Experimental, planned |
| 7 | Voice chat | Last priority: Whisper + LLM + Kokoro/Piper |

Capability exploration runs alongside every phase, including existing LLMs. Benchmark independently before integration. No changes to accepted profiles without evidence. Voice transcription and synthesis are not standalone product features.

## Next imaging investigation

Build stable-diffusion.cpp with Vulkan without changing BIOS/kernel/driver. Stop llama-server first. Establish model compatibility, fixed-seed generation, elapsed time, memory pressure, output quality and practical resolution limits. Compare 512, 768 and 1024 square resolutions where supported. Record steps, sampler, guidance, quantisation, encoder/VAE and engine revision. Compare editing, text rendering and prompt adherence only where supported. Third-party results at https://github.com/akandr/bc250 are leads, not our own measurements.

## Integration gate

Repeatable command, acceptable output, stable desktop, documented memory requirements, graceful cleanup, and regression tests for shared launcher logic. No arbitrary speed target until measured.
