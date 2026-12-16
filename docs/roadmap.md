# Roadmap

| Area | Status | Remaining work |
|---|---|---|
| Language and coding | Primary and specialist models selected | Current profiles in resource manager and GTK |
| Agentic web research | Six-case suite completed sustainably | Process lifecycle cleanup; verification as needed |
| Image generation/editing | CLI and native Web UI verified | Resource manager integration |
| Upscaling/restoration | Real-ESRGAN execution verified | Launcher integration; restoration quality not benchmarked |
| Multimodal understanding | Separate Qwen4 16K vision profile verified | Integration and native video-input test if useful |
| General chat | Optional GPT-OSS Heretic retained | No additional derivatives required unless a meaningful capability differs |
| Speech | Piper/Whisper tested independently; Jenny approved | **Next: test coexistence with Qwen4** |
| Document/repository retrieval | Planned | Embeddings and retrieval not validated |
| Video generation | Deferred | Revisit only for a meaningful new candidate or user request |

## Ordered next work

1. Run the [speech coexistence experiment](speech.md), with the validated Qwen4 64K text-only configuration, active watchdog and separate on-demand Jenny and Whisper tests. Record peak memory and recovery. Do not blindly start both engines.
2. Implement the [resource manager](architecture.md) using TDD: exclusive heavyweight ownership, process groups and cleanup, readiness, switching, memory monitoring, preserved logs and session continuity. Workload routing is not implemented yet.
3. Update the GTK3 launcher to expose the accepted profiles. Reuse native browser UIs; regression-test start/stop, browser, permissions and modelling of memory constraints. Add speech/vision/imaging only with proven lifecycle rules.
4. Optimise clocks and thermals only after stable integration. Run targeted comparable benchmarks where a remaining decision needs evidence.
5. Review model-file retention only with explicit approval. No deletion is authorised by this roadmap.

## Integration gate

A repeatable command; satisfactory output; responsive desktop; measured physical memory/pressure; graceful cleanup; tests for shared process logic. Full allocated model context does not establish full populated-context stability. No arbitrary speed target before measurement. Do not repeat completed suites without a decision the new result could change.
