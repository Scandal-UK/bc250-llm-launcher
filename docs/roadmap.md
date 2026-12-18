# Roadmap

## Current position — 18 December 2026

| Area | Status | Next step |
|---|---|---|
| Qwen4 language/research | 64K Q8 profile completed six Hermes research cases with responsive desktop; full-context/indefinite stability unproven | Preserve as a specialist profile; no routine rerun without a decision to inform |
| MiniCPM5 agent | Hermes v1.0.6 custom provider `bc250`; default model smoke and doctor checks passed | Keep as current lighter Hermes default |
| Speech | Piper and Whisper functional through Hermes; MiniCPM5 concurrency gate passed | Keep monitored; design voice UX only when requested |
| Vision | Separate Qwen4 F16 projector synthetic checks passed | Test Hermes integration separately if needed |
| Imaging | FLUX.2 Klein 4B/9B and native UI verified; 4B default | Integrate lifecycle after resource manager; do not assume concurrent safety |
| Upscaling | Real-ESRGAN x4plus CLI verified to 8192² | Launcher integration only if useful |
| Video generation | Evaluated; quality inadequate | Deferred; do not restart without a new candidate or explicit request |
| GTK3 launcher | Historical Qwen3 profiles | Update to current profiles after process lifecycle is designed |
| Workload manager | Not implemented | Next engineering phase |

## Ordered next work

1. **Define and implement workload orchestration.** Manage llama.cpp (port 8080), stable-diffusion.cpp (port 1234) and independent CPU speech processes. Use explicit profiles, process groups, readiness, cancellation, cleanup, memory monitoring and log retention. Keep heavy workloads exclusive unless measured coexistence evidence exists.
2. **Preserve the validated speech composition.** Hermes TTS/STT tools are functional and MiniCPM5-plus-speech passed. Do not generalise this to Qwen4 or imaging.
3. **Update the GTK3 launcher** only after the lifecycle contract is tested; the current GUI defaults are historical. Reuse native web UIs.
4. **Add acceptance tests** for start, ready, request, cancellation, stop, switching, orphan cleanup and memory guard behaviour.
5. **Optimise performance and thermals** only after integration is stable and only where measurements support a change.
6. **Retain model files** until there is explicit approval to remove them.

## Deferred work

Video generation remains deferred on quality grounds. Do not repeat completed benchmark suites or restart model-selection research without a specific decision that new evidence could change. No upstream source patches, system tuning or model deletion are authorised by this roadmap.

## Integration gate

A workload is accepted only with a reproducible command, acceptable output, measured physical-memory behaviour, responsive desktop, graceful cleanup, preserved evidence and regression tests for shared lifecycle code. A configured context length is not proof that the context was fully populated or stable indefinitely.
