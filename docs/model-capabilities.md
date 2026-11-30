# Model capabilities

Status as of 29 November 2026. The current configurations are accepted as the initial baseline; capability validation is ongoing.

| Capability | Qwen3.5 9B | Qwen3.6 35B | Qwen3-Coder 30B |
|---|---|---|---|
| C# TDD | Tested; errors | Not systematically tested | Preferred initial answer; not compiled |
| General reasoning | Not systematically tested | Tested; useful but imperfect | Not systematically tested |
| Vision | Candidate with matching mmproj | Candidate with matching mmproj | Text only |
| JSON/schema output | Pending | Pending | Pending |
| Tool calling | Pending | Pending | Pending |
| Long populated context | Pending | Pending | Pending |
| Voice | Future external speech pipeline | Future external speech pipeline | Future external speech pipeline |

None of these text LLMs is an image generator. Vision support must be verified with the exact projector and inference build. Tool calling requires a client to execute tools; it does not grant the model direct access to the machine.

## Quality observations

The coding prompt asked for the smallest meaningful failing C# unit test for a generic thread-safe cache, using xUnit, FluentAssertions and TimeProvider, with no implementation before the test. The general reasoning prompt asked the model to explain why the BC-250's shared RAM, VRAM and GTT cannot be added together as independent memory pools.

Qwen3-Coder was preferred for the initial coding task and delivered the highest measured generation throughput. Qwen3.6 was selected for general use because it produced a more comprehensive technical explanation. Qwen3.5 remains useful when other desktop applications need more memory, or a larger context is required. These are qualitative observations from a small set of prompts, not a comprehensive accuracy benchmark.

| Interactive test                | Prompt tokens | Generated tokens | Generation t/s | Total time |
|---------------------------------|--------------:|-----------------:|---------------:|-----------:|
| 9B, 128K, thinking on, coding   |           144 |            6,504 |          52.06 |   125.39 s |
| 9B, 128K, thinking off, coding  |           140 |              422 |          53.49 |     8.32 s |
| 35B, 32K, thinking off, general |           189 |            1,949 |          89.31 |    22.33 s |

Disabling thinking reduced the 9B response time by approximately 15 times in this test. Its reasoning trace repeatedly reconsidered the same decisions. Both answers still contained C# errors (invalid TimeProvider construction and flawed cache assertions/contracts). The 35B general answer was useful but also contained simplifications about GTT, swap and GPU contention. Generated code and technical claims still need review.

Thinking is therefore disabled by default where supported, rather than assuming that additional reasoning always improves the answer. The comparison is based on single runs, not a controlled quality study.

## Evaluation method

Use fresh conversations, identical prompts, record sampling settings and seeds where supported, repeat runs, and retain outputs after checking for private information. Compile and run generated code in a disposable project. Score each criterion separately: pass, partial, fail or not tested. Do not equate throughput with correctness. See [test cases](../benchmarks/language/cases.md).

## Imaging (30 November 2026)

| Capability | Klein 4B Q4_0 | Klein 9B Q4_0 |
|---|---|---|
| Text-to-image | Verified through 2048 square | Verified through 1536 square |
| Single reference, 1024 | Verified CLI and UI | Verified CLI |
| Two references, 1024 | Verified CLI and UI | Verified CLI |
| Text rendering / unrelated references | Pending | Pending |
| Native Web UI generation / switching | Verified | Verified |
| Standalone upscaling | Verified via separate ESRGAN CLI | Same |

See [imaging findings](imaging.md) for timings, qualitative observations and the 9B 2048 failure.
