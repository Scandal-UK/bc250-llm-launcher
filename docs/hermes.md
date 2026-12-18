# Hermes Agent and OpenCode

## Current Hermes configuration — 17 December 2026

Hermes Agent was upgraded to v1.0.6 and configured with custom provider `bc250`. The default model is `minicpm5`, served locally through the OpenAI-compatible llama.cpp endpoint at `http://127.0.0.1:8080/v1`. The API key is the local placeholder `local`; keep the endpoint bound to loopback. `hermes doctor` passed all checks and the model smoke test returned `OK` in 2.151 seconds.

The previous Qwen4 setup remains documented as a separately validated specialist profile. It uses a 65,536-token context because Hermes enforces a 64,000-token minimum for ordinary custom providers. Do not assume the Qwen4 profile is the current default after the MiniCPM5 change.

## Speech tools

Hermes TTS uses the Piper provider through `text_to_speech`. A smoke test generated a valid 22.05 kHz mono MP3, 28,543 bytes, in 2.061 seconds; the full agent interaction took 21.003 seconds.

Hermes STT uses faster-whisper. The integration import was moved to `speech.transcription.transcriber`; the prerecorded sample transcribed successfully in 2.682 seconds. The standalone speech benchmark and the MiniCPM5 concurrency test are documented in [speech](speech.md). These checks establish tool functionality, not microphone capture or a complete live voice conversation.

## Qwen4 specialist profile

The validated Qwen4 64K command and cache settings are recorded in [language-server.md](language-server.md). Keep Q8_0 K/V, `--cache-ram 0`, `--ctx-checkpoints 0`, ordinary prompt caching and parallelism 1. Do not add the vision projector to this profile without a separate test.

Earlier research configuration included DDGS web search, Firecrawl extraction, local Chromium and the CLI toolsets for terminal, file, web, browser, code execution, vision, video analysis, skills, task planning, memory, context engine, session search and clarification. Tool availability and enablement can change; use `hermes doctor` and inspect the active config before troubleshooting.

## Operational cautions

- Inspect the exact model ID returned by `/v1/models` when configuring clients.
- Inspect surviving Hermes processes and outstanding requests before restarting a server. A closed terminal did not guarantee that agent requests had stopped in a previous run.
- Do not infer task completion from exit code alone; inspect finish reason and output token caps.
- Keep tool permissions scoped, especially writes and shell execution.

## OpenCode

OpenCode was previously configured using `@ai-sdk/openai-compatible` against the same loopback API. Its recorded Qwen4 profile used context 65,536, output 8,192, tool calls and reasoning enabled at low effort; edit and bash required approval, while external-directory access and web tools were denied. Recheck the live config before using it with MiniCPM5; this is not a validated MiniCPM5 configuration.
