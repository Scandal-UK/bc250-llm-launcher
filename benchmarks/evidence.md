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

## Speech and MiniCPM5 concurrency (17 December 2026)

| Evidence file | Contents |
|---|---|
| `evidence/speech-2026-12-17.json` | Piper and Whisper timing, RSS, available RAM, PSI and synthetic WER results |
| `evidence/minicpm5-speech-baseline.json` | MiniCPM5 generation baseline without speech |
| `evidence/minicpm5-speech-concurrent.json` | Matching generation measurement while speech ran |
| `evidence/hermes-piper-smoke.jsonl` | Hermes Piper tool invocation and generated MP3 verification |
| `evidence/HA-minicpm5.json` | Three Hermes agent acceptance checks on MiniCPM5 |
| `evidence/WR-minicpm5.json` | Three selected MiniCPM5 web-research cases; manual evidence review remains required |

Hermes STT integration was also tested successfully after changing the import to `speech.transcription.transcriber`; the recorded local transcription completed in 2.682 seconds.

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

## Sequential imaging / LLM lifecycle (18 December 2026)

The 18 December console test record is documented in [docs/imaging.md](../docs/imaging.md). It verified native FLUX.2 Klein 4B generation, expiry of the 60-second imaging residency, MiniCPM5 load and routed inference, and final unload. The measurements were captured directly from `free -h`, `/proc/pressure/memory` and `mem_info_gtt_used`; no raw log or JSON artefact was retained in the repository.

Key GTT readings: 212,033,536 bytes before generation; 4,602,937,344 bytes after generation; 226,713,600 bytes after the 90-second TTL wait; 245,194,752 bytes after MiniCPM5 unload. Final RAM use returned to 3.3 GiB. This is a sequential hand-off test, not evidence of simultaneous imaging/language coexistence.

## Provenance and limitations

The base documentation is the 30 November 2026 archive, updated with the 16 December documentation overlay and 17 December speech/Hermes evidence. The 17 December speech and MiniCPM5 concurrency results are included as raw JSON/JSONL files. Historical timings and subjective assessments are retained as reported. No new hardware benchmark was run during this documentation update; the new figures are taken from the archived raw results.
