# Hermes Agent and OpenCode

## Hermes installation and configuration

Hermes Agent v0.23.6 was reinstalled using the official installer after the first installation appeared incomplete. The package manager reported `outcome: ok` and successful venv rebuild. DDGS was installed through `hermes tools`, not system pip; Arch/CachyOS uses an externally managed system Python. The active venv is a versioned path under `~/.hermes/installs/`; determine it from `hermes doctor` rather than hard-coding an old generation.

The primary model server must be the [64K Qwen4 text profile](language-server.md). Select custom OpenAI-compatible endpoint, base URL `http://127.0.0.1:8080/v1`, placeholder API key `local`, and the exact model ID from `/v1/models`. Local terminal backend.

```fish
hermes config set model.context_length 65536
hermes config set terminal.backend local
hermes config set model.reasoning_effort low
hermes doctor
```

The earlier reasoning configuration also needed a YAML dictionary (enabled: true, effort: low) with correct indentation. The exact parent key was not captured; inspect the installed config and recognised keys rather than assuming an unverified key. `agent.reasoning_effort` was reported unrecognised; `agent.reasoning_echo` is not an effort control. Compression settings did not fix the context error.

### Why 64K is necessary

The installed source `agent/agent_init.py`, function `_enforce_minimum_context`, rejects contexts below 64,000 tokens for ordinary custom local providers. Direct llama.cpp API calls at smaller sizes succeeded while Hermes returned a misleading "conversation has grown too long" error with zero tokens and no server request. Use 65,536 for both actual server allocation and Hermes config. Do not fake the reported context or patch Hermes.

### Tools and operational status

DDGS web search; Firecrawl extraction provider selection (no credentials configured in the pasted setup; extraction success is case-dependent); installed local Chromium. CLI tools enabled during research included terminal, file, web, browser, code execution, vision, video analysis, skills, task planning, memory, context engine, session search and clarification. The earlier isolated memory and skill tests passed; verify current enabled toolsets as necessary. Provider availability in doctor is not proof a tool is enabled or usable. Piper and faster-whisper installed, native voice integration pending.

Doctor also reported a legacy custom provider configuration warning and upstream npm lockfile audit warnings. The local endpoint functioned; no manual dependency lockfile changes or credential configuration are required to resume. Follow upstream fixes when appropriate.

## Minimal agent smoke test

With the correct server running, use the exact model ID returned from the local endpoint:

```fish
hermes chat --oneshot --provider custom \
    --base-url http://127.0.0.1:8080/v1 --api-key local \
    --model "$HOME/Models/Qwen4-35B-A3B/Qwen4-35B-A3B-UD-IQ2_XXS-00001-of-00002.gguf" \
    --max-turns 1 --format stream-json -q "Reply with exactly OK."
```

Use a fresh session and verify the server receives the request. A medium reasoning template error must be corrected before evaluating the model. Once a suite finishes or is cancelled, inspect surviving Hermes processes before restarting a server; closing the terminal did not prevent outstanding requests from resuming in a previous run.

## Web research results

The final six-task WR run used web-only toolsets and completed at stable desktop pressure. See [benchmarks](benchmarks.md) for the per-case measurements and [memory](memory.md) for the cache settings. Raw outputs are retained separately from Git. Do not re-run the suite simply because it exists.

## OpenCode

Custom provider `@ai-sdk/openai-compatible`, same loopback endpoint and model ID. Qwen4 context 65536, output 8192, tool_call true, reasoning true, low effort. Edit and bash ask; external_directory, webfetch and websearch deny. OpenCode is a separate agent client. See [agent coding evaluations](benchmarks.md) for the tests that established model choice.

An output cap can terminate a generation without filling the context: one logged task completed exactly 8192 generated tokens and `truncated = 0`. Inspect API finish reason and output limit; do not treat that flag as proof the requested task finished.
