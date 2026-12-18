# Current language inference profiles

Recorded December 2026. Run commands from `~/Projects/llama.cpp` with all other heavyweight inference stopped. These are manually validated profiles, not the current GTK launcher choices. The installed versions are recorded in [hardware](hardware.md).

## Native build

Use the recorded Vulkan build; if rebuilding, check the resulting revision and CLI options. The previous build used:

```fish
cmake --fresh -B build -DGGML_VULKAN=ON -DCMAKE_BUILD_TYPE=Release
cmake --build build --config Release -j 6
```

Dependencies include Vulkan headers and ICD loader, shaderc and SPIR-V headers. Do not patch upstream or replace the working driver to reproduce these results.

## Selected language profiles

Qwen4 remains the validated high-capability engineering/research profile. Hermes v1.0.6 now uses MiniCPM5 as its default model for the lighter agent workflow; the MiniCPM5 model details are recorded below. Do not conflate the Hermes default with the separate Qwen4 profile.

| Role | Local path |
|---|---|
| Qwen4 engineering/research profile | `~/Models/Qwen4-35B-A3B/Qwen4-35B-A3B-UD-IQ2_XXS-00001-of-00002.gguf` |
| Specialist | `~/Models/gpt-oss-20b-MXFP4.gguf` |
| Optional chat | `~/Models/p-e-w_gpt-oss-20b-heretic-MXFP4_MOE.gguf` |

Qwen4 requires both shards in the same directory; total disk size 21.78 GiB. The optional GPT-OSS derivative is from bartowski/p-e-w_gpt-oss-20b-heretic-GGUF. Keep these existing model files; download locations for all current exact variants have not been independently reconfirmed. Do not delete other evaluated weights without approval.

## Qwen4 text / Hermes (validated)

```fish
./build/bin/llama-server \
    -m ~/Models/Qwen4-35B-A3B/Qwen4-35B-A3B-UD-IQ2_XXS-00001-of-00002.gguf \
    -ngl 99 -c 65536 --lazy-mode on -fa on \
    --cache-type-k q8_0 --cache-type-v q8_0 \
    --cache-ram 0 --ctx-checkpoints 0 \
    --parallel 1 --temp 1.0 --top-p 0.95 --top-k 20 --min-p 0.0 --seed 42 \
    --chat-template-kwargs '{"reasoning_effort":"low"}' \
    --host 127.0.0.1 --port 8080
```

Lazy mode uses disk-backed ngram embeddings. Q8_0 K/V caches, zero host prompt-cache budget and zero context checkpoints are intentional. Ordinary prompt caching remains on. Do not add the projector or change context/cache settings to this profile without new measurements.

The server binds to loopback at port 8080, OpenAI-compatible base URL `http://127.0.0.1:8080/v1`. This manual benchmark launch has no configured server-side API key; the client placeholder `local` is not authentication. Do not expose it to the network. The legacy launcher separately generates an API key.

```fish
curl -s http://127.0.0.1:8080/v1/models
curl -s http://127.0.0.1:8080/v1/chat/completions \
    -H 'Content-Type: application/json' \
    -d '{"messages":[{"role":"user","content":"Reply with exactly OK."}],"max_tokens":512}'
```

Use low reasoning for this model. The observed template error rejected medium and listed low, high and xhigh; disabling reasoning is a separate supported mode. Do not assume GPT-OSS settings transfer unchanged. See [Hermes configuration](hermes.md) and [memory watchdog](memory.md).

## MiniCPM5 — current Hermes default

- Model: MiniCPM5-15B-A2.5B, Q4_K_M (`Q4_K - Medium`).
- Local file: `~/Models/MiniCPM5-15B-A2.5B/MiniCPM5-15B-A2.5B-Q4_K_M.gguf`.
- Recorded llama.cpp build fingerprint: `b13368-7b923e60a`.
- Hermes provider: `bc250`; model alias: `minicpm5`.
- This profile passed the recorded Hermes tool smoke checks and a MiniCPM5-plus-speech concurrency experiment. The exact launch command and full profile arguments were not preserved in the evidence bundle; inspect the live server process/configuration before reproducing rather than inventing flags.

## Other language profiles

GPT-OSS original: 32K Q8_0 caches for agent/specialist trials, temperature 0.2, seed 42, medium reasoning. Heretic MXFP4_MOE: tested at 16K for chat. These are recorded test settings, not a validated Hermes setup. Hermes cannot use a 16K or 32K context on this version. Do not infer unspecified launch flags from the Qwen4 command.

## Vision

Use the separate [16K vision profile](vision.md), not the 64K text/Hermes profile. Never run two heavyweight servers simultaneously on this shared-memory system.
