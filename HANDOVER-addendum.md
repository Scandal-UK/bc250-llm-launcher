# Handover addendum — sequential imaging / language lifecycle

Updated 18 December 2026. Add this note to the current engineering handover under the runtime/orchestration status.

A clean-start test using the existing five-terminal server arrangement verified the native stable-diffusion.cpp API and sequential hand-off to llama.cpp:

- Native `/sdcpp/v1/img_gen` selected recipe `flux2-klein-4b` at request time and returned HTTP 202; the 1024×1024 seed-42 job completed.
- With `--weight-residency-ttl 60`, a 90-second post-job wait returned GTT from 4,602,937,344 bytes to 226,713,600 bytes. RAM used fell from 7.5 GiB to 3.4 GiB.
- MiniCPM5 loaded after imaging expiry, returned `LLM_OK` through the router, and unloaded with `/models/unload?wait=1` returning success.
- Final snapshot after unload: RAM used 3.3 GiB, available 11 GiB, swap 19 MiB, GTT 245,194,752 bytes. Initial pre-image snapshot: RAM used 3.3 GiB, available 11 GiB, swap 2.9 MiB, GTT 212,033,536 bytes. PSI remained zero in recorded snapshots.

The test exposed router readiness behaviour. `/models/load` returns before the child server is ready; `/v1/models` can say `loaded` before its child `/health` endpoint returns 200. Extract the dynamic child port from the model's `status.args` (`--port` and the following argument), poll `http://127.0.0.1:<port>/health`, then send the completion through the router. A duplicate load returns HTTP 400, `model is already running`; treat an already-running model as present rather than trying to load it again. One first completion returned 503 even after a successful health probe; an immediate retry returned `LLM_OK`. The exact cause of that transient 503 was not isolated, so retain bounded retry/error handling.

This verifies sequential reclamation and hand-off only. It does not establish concurrent imaging-plus-language safety, indefinite stability, or a completed workload supervisor. No server startup commands, system settings or third-party source were changed. Detailed measurements and API notes are in [docs/imaging.md](docs/imaging.md).
