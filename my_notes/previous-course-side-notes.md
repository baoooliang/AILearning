# Previous course: side notes for review

Collected: 2026-10-03  
Source: [Original course notes](../notes.md)

This file collects all four **Side note** blocks from `notes.md`, organized by lesson. The quoted blocks preserve the original wording and examples; the broader course outline is intentionally omitted. The original file is unchanged.

## Quick review

| Lesson | Side note | Main takeaway |
|---|---|---|
| 1-2 | Chat Completions vs. Responses API | Understand the provider interface and where conversation/tool orchestration is handled. |
| 1-3 | Two streaming layers | Model execution and browser delivery can be separate asynchronous tasks. |
| 1-3 | Cancellation | Signal cooperative cancellation and cancel the task waiting on I/O; clean up the actual work. |
| 1-5 / 1-7 | Repair loop | Repair invalid model output within a bounded retry loop before allowing tool execution. |

## Reading the original excerpts

These are historical course notes, not a complete specification of current provider APIs. The API comparison summarizes the course's selected adapters. The cancellation snippets are partial excerpts, not standalone runnable Python. In particular, the `except` excerpt assumes an enclosing `try`.

## 1. Chat Completions vs. Responses API

Course context: [1-2: Provider Adapter / Model Harness](../knowledge/week01/1-2.md). Original location: `notes.md`, line 19.

> **Side note — Chat Completions vs. Responses API:**
> | Dimension | Chat Completions | Responses API |
> |---|---|---|
> | Style | Stateless request/response | Agent runtime with output items |
> | Output | `choices[0].message.content` (text) | `output_text`, typed `output` items |
> | Structured output | JSON mode + prompt injection | Native `json_schema` format |
> | When to use | Baseline, broad compatibility | Rich agent semantics needed |
>
> Course uses Chat Completions throughout (via DeepSeek's OpenAI-compatible endpoint). Use Responses API only when richer agent semantics are needed — the course achieves equivalent behavior by building the structure manually (ToolRuntime, ToolDefinition, governance pipeline).

## 2. Two streaming layers

Course context: [1-3: Streaming](../knowledge/week01/1-3.md). Original location: `notes.md`, line 85.

> **Side note — Two streaming layers:** The 6-layer harness has two distinct async layers that run concurrently in the same event loop.
> - **Layer 1 (Model → Event Store):** `asyncio.create_task(execute_run)` runs in the background; `async for chunk in AsyncOpenAI stream` drives an async generator; each chunk is normalized and written via `await state.append(RunEvent)`, which calls `asyncio.Condition.notify_all()` (or `Redis PUBLISH` in prod).
> - **Layer 2 (Event Store → Client):** The FastAPI SSE endpoint runs `subscribe()` as a separate coroutine; it sleeps on `asyncio.Condition.wait()` (or Redis PubSub) until Layer 1 notifies it, then yields SSE-encoded frames to the browser.
> - Key consequence: client disconnect kills Layer 2 (the subscriber) but Layer 1 (the model loop) keeps running — they are decoupled through the Event Store.

## 3. Cancellation (3 mechanisms)

Course context: [1-3: Streaming](../knowledge/week01/1-3.md). Original location: `notes.md`, line 90.

> **Side note — Cancellation (3 mechanisms):** Task is created on `POST /runs`; cancelled on `POST /runs/{id}/cancel` via two signals used together.
> ```python
> # POST /v1/runs — task creation
> task = asyncio.create_task(execute_run(state, model, messages))
> RUN_TASKS[run_id] = task
>
> # POST /v1/runs/{id}/cancel — two signals
> state.cancel_event.set()   # cooperative: loop checks this flag each iteration
> task.cancel()              # forced: injects CancelledError at next `await`
> ```
> ```python
> # Inside execute_run — cooperative checkpoint + forced handler
> async for model_event in model.stream(messages):
>     if state.cancel_event.is_set():          # checked between every chunk
>         await state.append("run.cancelled", {"partial_text": ...})
>         return                               # clean exit, state saved
>     ...
>
> # CancelledError fires if task.cancel() hits while awaiting a chunk
> except asyncio.CancelledError:
>     await state.append("run.cancelled", {"partial_text": ...})
>     raise    # MUST re-raise — never swallow with `except Exception`
> ```
> - `cancel_event.set()` handles the between-chunk case (deterministic, clean).
> - `task.cancel()` handles the mid-`await` case (non-deterministic, e.g. waiting for first token).
> - When `CancelledError` propagates into httpx, it closes the TCP socket → provider detects broken pipe → stops streaming (and usually stops GPU inference too, though buffered tokens may already be computed).

## 4. Repair loop (where it lives)

Course context: [1-5: Structured Output](../knowledge/week01/1-5.md). Original location: `notes.md`, line 214.

> **Side note — Repair loop (where it lives):** When validation fails, the loop appends the bad output + a repair instruction to `messages` and calls the model again — never re-runs tools.
> ```python
> messages.append({"role": "assistant", "content": raw})   # model's bad output
> messages.append({"role": "user", "content": build_repair_message(issues)})  # fix instruction
> raw = call_model(messages, schema)  # retry
> ```
> - **In 1-5**: repair lives in `safe_decide()` at the Harness level — Agent Loop only ever receives a valid decision or `"failed"` status.
> - **In 1-7 Gateway**: repair lives inside `GatewayService.call_json()` (`structured_output_retries` in config) — agent never sees bad output; gets HTTP 422 only after all retries exhausted.
> - Rule: repair consumes the **retry budget**, not the tool budget — failed validations never trigger extra tool calls.

## Clarifications to retain alongside the excerpts

- **API versus harness:** A model API and an agent harness are different layers. Using an API with richer output items does not remove application responsibilities for custom tool execution and governance. The first table describes the course examples; do not read its JSON-mode row as a universal limit on every Chat Completions provider/model.
- **Disconnect versus cancellation:** The browser disconnect behavior described above belongs to this decoupled event-store design. Other applications can deliberately cancel the run when the subscriber disconnects.
- **Cancellation is a request:** The cancellation note lists task creation plus two cancellation signals, rather than three independent cancellation methods. `task.cancel()` requests coroutine cancellation; it is not an OS process kill or a rollback of completed tool effects. Closing the local stream does not establish that remote inference and billing stopped immediately.
- **Repair versus replay:** The repair loop described here retries generation/validation. It should not blindly repeat a tool with external side effects. A schema-valid decision still needs authorization and business-rule checks before execution.

Related course readings: [1-3: streaming and cancellation](../knowledge/week01/1-3.md), [1-5: validation and repair](../knowledge/week01/1-5.md), [1-7: production gateway](../knowledge/week01/1-7.md), [2-4: tool governance](../knowledge/week02/2-4.md), and [3-3: recovery and uncertain writes](../knowledge/week03/3-3.md).

## Self-check questions

1. Who maintains conversation context when calling a model API directly, and who does it when using an agent SDK?
2. Why can the browser stop receiving events while the model run continues?
3. What is the difference between setting a cancellation flag and cancelling an asyncio task?
4. Why does a local cancellation not prove a remote action was rolled back?
5. Where do the lesson 1-5 and lesson 1-7 repair loops live?
6. Why should an invalid model decision consume repair budget without triggering tool execution?

For the later discussion connecting these concepts to Claude Agent SDK and AWS, see [Agent SDK, AgentCore, and sandbox review](2026-10-03-agent-sdk-agentcore-and-sandbox.md).
