# Roadmap

| Phase | Work | Status |
|---|---|---|
| 1 | Language and coding launcher | Configurations accepted; GUI acceptance pending |
| 2 | Image generation and editing | Initial research complete; CLI and native Web UI verified; launcher integration pending |
| 3 | Upscaling and restoration | Real-ESRGAN CLI verified to 8192 square; restoration quality not benchmarked |
| 4 | Multimodal understanding | Planned: matching Qwen vision projectors |
| 5 | Document and repository search | Planned: embeddings and retrieval |
| 6 | Video generation | Next investigation; experimental |
| 7 | Voice chat | Last priority: Whisper + LLM + Kokoro/Piper |

Capability exploration runs alongside every phase, including existing LLMs. Benchmark independently before integration. No changes to accepted profiles without evidence. Voice transcription and synthesis are not standalone product features.

## Next investigation

Explore local video generation on the BC-250 using supported upstream options. Establish feasible models, resolution, duration, memory and output quality before integration. Imaging setup is documented in [imaging findings](imaging.md), [server setup](imaging-server.md) and [upscaling](upscaling.md). Multimodal understanding and retrieval remain planned; voice remains last. No third-party patches or system tuning are required for the accepted imaging profiles.

## Integration gate

Repeatable command, acceptable output, stable desktop, documented memory requirements, graceful cleanup, and regression tests for shared launcher logic. No arbitrary speed target until measured.
