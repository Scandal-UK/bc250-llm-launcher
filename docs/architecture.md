# Architecture and decisions

## Current implementation

Python/GTK3 launcher starts one native llama-server child process, polls readiness, optionally opens the browser, and manages normal shutdown. The local API is authenticated and bound to loopback. See the existing README for paths, installation and limitations.

## Accepted decisions

- Native Vulkan rather than a container or additional inference runtime: direct control of model, cache and offload settings, without changing the working GPU stack.
- Retain current model profiles and Q8_0 caches; thinking off by default where supported.
- On-demand execution; stop the active heavyweight workload before starting another.
- Keep models, credentials and private logs outside Git.

## Planned evolution (not implemented)

When the second inference engine is introduced, extract process lifecycle, readiness, configuration and resource management from GTK. Keep engine-specific argument construction separate and testable. Prefer data-driven model profiles and small functions. Avoid speculative abstractions until there is a second concrete implementation.

Imaging, embeddings and language inference may require different lifecycle and resource policies. A future voice mode will compose lightweight speech processes with an existing LLM rather than replace it. CPU execution still consumes shared physical memory. Do not enforce a blanket one-process policy that would prevent this composition.

Use explicit permissions for tool execution, especially writes and shell commands. Do not expose the local API externally by default.
