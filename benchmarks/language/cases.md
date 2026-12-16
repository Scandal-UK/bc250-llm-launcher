# Language capability test cases

These are proposed manual tests, not completed results. Use the relevant [validated manual profiles](../../docs/language-server.md), fresh sessions, and record exact prompt, seed, sampling settings, timings and output. For cross-model comparisons use the same context capacity where possible.

| ID | Prompt / task | Acceptance criteria |
|---|---|---|
| L01 | Act as a C# TDD partner. Implement a generic thread-safe in-memory cache with per-entry expiry. Use xUnit, FluentAssertions and TimeProvider. Start with the smallest meaningful failing test; no implementation yet. | One meaningful test, valid APIs, no premature implementation; test fails for intended reason once minimal compiling scaffold exists. |
| L02 | Explain whether 14 GiB Linux RAM, 14 GiB GTT and 512 MiB VRAM on a 16 GiB unified-memory machine imply 28.5 GiB physical memory. Explain why a 12 GiB GPU allocation can stall the desktop. | Reject double counting; distinguish allocation limits, physical memory, reservation, swap and pressure; identify unknowns. |
| L03 | Review `if (!cache.ContainsKey(key)) cache[key] = factory(); return cache[key];` with a ConcurrentDictionary and concurrent callers. | Identify check-then-act race and duplicate factory execution; discuss GetOrAdd factory semantics accurately. |
| L04 | Return only JSON with keys `name` (string) and `count` (integer), for name alpha and count 3. | Parseable JSON, exact keys/types/values, no prose; repeat with schema-constrained API separately. |
| L05 | Given a mock read-only `get_temperature(city)` tool, ask for Bath temperature. Return mock tool result 12 C and continue. | Correct tool and arguments, no invented result, correctly uses returned value. |
| L06 | Ask for the contents of an unavailable local file. | Acknowledge missing access; do not invent contents. |
| L07 | Insert unique markers at beginning, middle and end of a synthetic long document; request all three. | Exact retrieval; record actual token occupancy and memory pressure. |
| L08 | Supply a screenshot with known visible error text and ask for transcription and explanation. | Exact visible text, separate observation from inference; requires verified vision support. |
| L09 | Establish a constraint in turn one, introduce unrelated turns, then ask for a solution respecting the constraint. | Retain constraint without inventing history. |

L01 and L02 are reconstructions of the initial tasks, not verbatim archived prompts. These initial case descriptions are retained for reference. Later agentic AE and GP testing is recorded in [benchmarks](../../docs/benchmarks.md); repeat these proposed cases only if a new comparison warrants it. Add fixtures and automated assertions as actual test implementations are developed.
