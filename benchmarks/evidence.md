# Evidence register

The following artefacts were retained during research. File names refer to archived results, not files in the Git tree. Raw logs, sessions, media and model files are intentionally excluded from this documentation overlay; retain the private research archive separately. The prior handover bundle contains the latest two raw records and the script snapshots below.

## Latest sustainable WR run

| Archive member | SHA-256 |
|---|---|
| `evidence/WR-qwen4(4).json` | `c3a267a85571d0cd7f29df91ce8506116fdd836354942355b8b470beabd24257` |
| `evidence/qwen4-memory-16k(2).jsonl` | `555299febdfcc6a9cd9f38757fe05866e529d4caf6f0b9844cb36cce6a6eba4b` |

## Other archived results (historical names)

| Research | Evidence / runner snapshots |
|---|---|
| Agentic coding | `AE-01-Qwen4(1).json`, `AE-02-Qwen4.json`, `AE-03-Qwen4.json`, `AE-04-Qwen4.json`, `AE-04-cont-Qwen4.json`; corresponding GPT-OSS and Qwen3-Coder AE logs; `AE-03-acceptance.zip` |
| General chat | `GP-qwen35-original.json`, `GP-gptoss-original.json`, `GP-qwen35-heretic.json`, `GP-gptoss-heretic.json` |
| Vision | `VIS-qwen4.json`, `VIS-qwen4(1).json`, `VIS-qwen4(2).json` |
| Hermes | `HA-qwen4.json`, `HA-qwen4(1).json`, `HA-phase2-qwen4.json`, `HA-03-ddgs.jsonl` |
| Speech | `speech.json` |
| Earlier WR / memory | `WR-qwen4.json` through `WR-qwen4(3).json`; `qwen4-memory-16k.jsonl`, `qwen4-memory-16k(1).jsonl` (filenames do not establish actual context size) |
| Imaging | `flux2-klein-4b.json`, `flux2-klein-9b.json` and associated seeded image outputs and server logs |
| Video | `ltx23-distilled-q2k-i2v-hires-1024x640-33f-seed42.log`, `ltx23-distilled-q2k-i2v-hires-768x512-65f-tile128-seed42.log`, `ltx23-distilled-q2k-i2v-hires-640x384-121f-tile128-seed42.log`, associated WEBM/memory logs; Wan, LingBot and Hunyuan trial logs |

## Existing benchmark runner snapshots

The earlier private handover archive has these files under `scripts/`:
- `bc250-ai.py`
- `gp-benchmark.py`
- `hermes-benchmark-phase2.py`
- `hermes-benchmark-v2.py`
- `hermes-web-benchmark.py`
- `memory-watchdog.py`
- `speech-benchmark.py`
- `vision-benchmark.py`

The original GTK launcher and desktop entry are also in the earlier handover bundle; they are historical snapshots. No Python files are changed by this documentation update. The speech runner loads both engines and is not suitable unchanged for the next coexistence gate. The watchdog supports a per-run `--output` option. The WR runner supports `--fresh`, `--case` and `--output`; choose an unused output path before starting, and never overwrite evidence inadvertently.

## Provenance and limitations

The base documentation is the 30 November 2026 archive, which includes imaging server, upscaling and the two recipe files. This update redistributes the 16 December handover into the topical documentation. The latest web and memory results come from the two hashed records above; older timings and assessments are retained as reported. Raw web claims were not independently live-verified, and no new hardware benchmarks or code acceptance runs were performed during this refactor.
