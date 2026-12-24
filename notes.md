# AI Agent Full-Stack Engineering — Course Notes

---

## Week 1: Model API Fundamentals

### 1-1: Agent Loop

- Core loop: `messages → LLM → tool call? → execute → append result → repeat`
- Lesson 1-1 uses regex to parse tool calls from raw model output (no native Function Calling)
- Model: `openai.OpenAI(base_url="https://api.deepseek.com", api_key=DEEPSEEK_API_KEY)`
- Always append tool results as `{"role": "tool", ...}` messages before next model call
- Loop ends when model returns plain text (no tool calls)

---

### 1-2: Provider Adapter / Model Harness

> **Side note — Chat Completions vs. Responses API:**
> | Dimension | Chat Completions | Responses API |
> |---|---|---|
> | Style | Stateless request/response | Agent runtime with output items |
> | Output | `choices[0].message.content` (text) | `output_text`, typed `output` items |
> | Structured output | JSON mode + prompt injection | Native `json_schema` format |
> | When to use | Baseline, broad compatibility | Rich agent semantics needed |
>
> Course uses Chat Completions throughout (via DeepSeek's OpenAI-compatible endpoint). Use Responses API only when richer agent semantics are needed — the course achieves equivalent behavior by building the structure manually (ToolRuntime, ToolDefinition, governance pipeline).

**Engineer's responsibilities (even when AI writes code):**
- Target verifiability, constraint enforcement, failure localization, change rollback

**Messages array = runtime state, not chat log:**
- `system`: instructions/constraints (set once)
- `user`: task input
- `assistant`: previous outputs fed back
- `tool`: tool execution results

**Parameters:**
- `temperature` controls randomness (not intelligence); default `0.2` for stable/reproducible output
- `0.0–0.3` → stable; `0.7–1.0` → variety. **Change only one param per experiment.**
- `max_tokens` = stop condition; `finish_reason == "length"` is a **failure**, not partial success
- Context budget: `system + user + history + tool results + reserved output <= context window`
  - ratio ≤ 0.75 → keep; ≤ 1.0 → summarize old tool results; > 1.0 → reject/externalize

**Structured output — 3 layers:**
```
Layer 1: JSON Schema   → defines shape
Layer 2: JSON mode     → forces syntactically valid JSON
Layer 3: Pydantic      → validates fields, enums, types, ranges
```

**Failure classification:**
- Transient (timeout, 429, 503) → retry with exponential backoff + jitter
- Non-retryable (401, 400) → fix at call site
- Model-layer (refusal, truncation, schema mismatch) → fix prompt/schema/budget

**Retry formula:** `delay = min(max_delay, base * 2^attempt) + uniform(0, 25% of exponential)`

**Provider Adapter pattern:**
```python
class ModelAdapter(ABC):
    @abstractmethod
    def generate(self, request: ModelRequest) -> ModelResult: ...

# Implementations: DeepSeekChatAdapter, OpenAIResponsesAdapter, FakeModelAdapter
```
- `ModelRequest` (frozen): `system`, `user`, `max_output_tokens`, `temperature`, `output_schema`
- `ModelResult`: `kind` ("text"/"structured"/"tool_calls"/"refusal"), `text`, `data`, `finish_reason`, token counts
- DeepSeek adapter: injects schema into system prompt + `response_format: {type: "json_object"}`
- OpenAI Responses adapter: uses native `json_schema` format
- Set `max_retries=0` on SDK client — retry is managed at application layer

**Context budget decision:**
```python
ratio = estimated_input / max_business_input
if ratio <= 0.75: return "keep"
if ratio <= 1.0: return "summarize_old_tool_results"
return "externalize_or_reject"
```

---

### 1-3: Streaming

> **Side note — Two streaming layers:** The 6-layer harness has two distinct async layers that run concurrently in the same event loop.
> - **Layer 1 (Model → Event Store):** `asyncio.create_task(execute_run)` runs in the background; `async for chunk in AsyncOpenAI stream` drives an async generator; each chunk is normalized and written via `await state.append(RunEvent)`, which calls `asyncio.Condition.notify_all()` (or `Redis PUBLISH` in prod).
> - **Layer 2 (Event Store → Client):** The FastAPI SSE endpoint runs `subscribe()` as a separate coroutine; it sleeps on `asyncio.Condition.wait()` (or Redis PubSub) until Layer 1 notifies it, then yields SSE-encoded frames to the browser.
> - Key consequence: client disconnect kills Layer 2 (the subscriber) but Layer 1 (the model loop) keeps running — they are decoupled through the Event Store.
>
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

**Why streaming matters:** makes execution observable (TTFT, progress, cancellation) — not faster inference

**Three latency metrics:**
- **TTFT** (Time to First Token): from request to first non-empty `text.delta` (not the role chunk!)
- **Generation time**: first token → stream completion
- **E2E**: total wall clock

**6-Layer Harness:**
```
Vendor Stream → Model Adapter → Agent Loop → Event Store → SSE Gateway → Client
```

**SSE format:**
```
id: 17
event: text.delta
data: {"run_id":"run_123","seq":17,"delta":"analyzing"}

: keep-alive
```

**RunEvent schema:**
```python
class RunEvent(BaseModel):
    schema_version: Literal["1"] = "1"
    run_id: str
    seq: int
    type: EventType  # run.started, text.delta, tool.started, tool.completed, run.completed, run.failed, run.cancelled
    created_at: datetime
    data: dict
```

**REST split (never mix):**
- `POST /v1/runs` → create run, start background task, return run_id
- `GET /v1/runs/{id}/events` → SSE subscription (does NOT re-invoke model)
- `POST /v1/runs/{id}/cancel` → set cancel signal

**Key rules:**
- Set `max_retries=0` — once business events emitted, SDK retry → duplicate output
- `finish_reason == "length"` → `run.failed` with `OUTPUT_TRUNCATED`
- Client disconnect ≠ run cancelled
- **Retry only before first business event emitted**; after → use Event Store replay
- Cancel state machine: `running → cancelling → cancelled` (never skip cancelling)
- Never swallow `CancelledError` with `except Exception`

**Failure recovery strategies:**
- R-01 Transport Resume: replay via `Last-Event-ID` (no model re-invocation)
- R-02 Model Retry: only if zero business events emitted; bounded retries
- R-03 Task Resume: checkpoint → restart from last step

**Error boundary:** never forward raw vendor chunks; always: `VendorChunk → ModelStreamEvent → RunEvent → SSE bytes`

**Client responsibilities:** render by type, deduplicate by `seq`, auto-reconnect
- Use `requestAnimationFrame` to throttle DOM repaints
- `AbortController.abort()` stops watching; `POST /cancel` stops doing

---

### 1-4: Prompt Engineering

**Core principle:** a prompt is a **behavioral contract** — not a magic phrase

**System prompt must contain 5 elements:**
- Role, Goal, Boundaries, Process, Output

**Observable vs vague constraints:**
```
Vague:      "Change as little code as possible"
Observable: "Only modify files required; don't refactor unrelated modules"
```

**Few-shot examples:** 2–3 high-quality examples > abstract rules; must represent true distribution

**Task decomposition:** Analyze → Execute → Check; output of one step = valid input for next

**Prompt template pattern (Jinja2 + StrictUndefined):**
```python
env = Environment(undefined=StrictUndefined)  # fails loudly on missing vars
# Trust boundaries:
# <project_rules trust="trusted_instruction">
# <observations trust="untrusted_data">
fingerprint = sha256(rendered.encode()).hexdigest()  # for tracing/versioning
```

**3 layers of injection defense:**
1. Prompt boundary: XML tags mark untrusted data regions
2. Model reminder: system prompt states untrusted content cannot modify permissions
3. Harness control: even if model is deceived, dangerous actions cannot execute

**Prompt versioning:**
- Patch → 1.0.0→1.0.1 (minor wording); Minor → 1.0.0→1.1.0 (new rule); Major → 1.0.0→2.0.0 (goal change)
- Minimum regression suite: normal + boundary + injection test cases

---

### 1-5: Structured Output

> **Side note — Repair loop (where it lives):** When validation fails, the loop appends the bad output + a repair instruction to `messages` and calls the model again — never re-runs tools.
> ```python
> messages.append({"role": "assistant", "content": raw})   # model's bad output
> messages.append({"role": "user", "content": build_repair_message(issues)})  # fix instruction
> raw = call_model(messages, schema)  # retry
> ```
> - **In 1-5**: repair lives in `safe_decide()` at the Harness level — Agent Loop only ever receives a valid decision or `"failed"` status.
> - **In 1-7 Gateway**: repair lives inside `GatewayService.call_json()` (`structured_output_retries` in config) — agent never sees bad output; gets HTTP 422 only after all retries exhausted.
> - Rule: repair consumes the **retry budget**, not the tool budget — failed validations never trigger extra tool calls.

**Why prompts alone are insufficient:**
- Engineer must: define action set, write business rules, set retry budget, design failure results

**3 tiers of enforcement (weakest → strongest):**
1. Prompt instruction only
2. JSON Mode (syntactically valid JSON)
3. Native Structured Output (token-level constraint + local `jsonschema.validate`)

**Pydantic model = 4 responsibilities:**
- Field rules (types, enums, lengths, cross-field validators)
- Schema generation: `model_json_schema()`
- Validation + object creation: `model_validate_json()`
- Diagnosable errors: `loc`, `type`, `msg`

**All-or-Nothing rule:** missing `action` field cannot be defaulted; extra field cannot be silently dropped

**Repair loop:**
```python
for call_index in range(max_repairs + 1):
    raw = call_model(messages, schema)
    validation = validate_decision(raw)
    if validation.valid: return validation.decision
    # append bad output + repair instruction to messages
    # raise StructuredOutputFailure after budget exhausted
```
- Repair message answers: where wrong, why wrong, what's allowed to change (only JSON, not task intent)

**Failure fallback:**
```
Repair (up to max_repairs) → Check cache → Hard FAILED
```
- `status`: "ok" (model), "degraded" (cache), "failed" (none)
- Cache valid only if: task_key matches, schema_version matches, created_at timezone-aware, age < max_age

---

### 1-6: LLM Gateway (Single-file)

**Purpose:** single boundary between all Agents and all model providers

**What Gateway centralizes:**
- Model allowlist + capability check
- Prompt template rendering
- Structured output validation (local `jsonschema.validate` always)
- Retry/fallback logic
- Token/cost/latency tracing

**Protocol isolation:** `LLMRequest` / `LLMResponse` decouple Agents from vendor schemas

**Structured output strategies:**
- `json_schema` mode → native OpenAI format
- `json_object` mode → inject schema into system prompt (DeepSeek fallback)

**Retry/fallback:**
```python
for model_name in dict.fromkeys([primary, "general-backup"]):
    for retry in range(2):
        try: return await provider.complete(...)
        except: if retryable and retry==0: sleep; continue; break
```
- `max_retries=0` on SDK client prevents retry multiplication (SDK×Gateway×Agent = explosion)

**3 Gateway invariants:**
1. Schema-invalid output never enters Agent Loop
2. After first streaming chunk, model must NOT switch
3. Same request/response/error protocol regardless of primary or backup

**Streaming SSE events:** `content.delta`, `response.completed`, `response.failed`

**CallTrace fields** (no prompt text, no model answers):
- `request_id`, `requested_model`, `actual_model`, `prompt_name/version`
- `input_tokens`, `output_tokens`, `cost_usd`, `latency_ms`, `attempts`, `status`, `error_code`

---

### 1-7: Production LLM Gateway (Multi-file)

**External API:** OpenAI-compatible (`/v1/chat/completions`, `/v1/responses`) — but internal models are own domain objects

**Routing strategies:**
- `priority`: try routes in order; move to next on failure
- `weighted_round_robin`: distribute proportionally to weights

**Circuit breaker:** tracks per-provider failures; after `failure_threshold` → "open" for `cooldown_seconds`

**Retry eligibility table (key cases):**
- Authentication → No
- Connection jitter / 429 / 503 → Limited retry before first token
- After streaming started → No blind re-generation
- Schema/output validation fail → Limited self-correction loop

**Backoff:** `delay = base * 2^attempt * uniform(0.75, 1.25)`

**Structured output — 2 layers:**
1. Request-time: `response_format.type = "json_schema"` to provider
2. Response-time: local `jsonschema.validate()` always; fence stripping; self-correction loop

**Prompt bundle:** versioned SQLite records with Jinja2 `SandboxedEnvironment` + `StrictUndefined`
- Callers reference `{id, variables, version}`; gateway injects rendered content

**UsageEvent dimensions:** correlation, routing, tokens, latency, resilience, outcome, cost, identity (16-char SHA-256 key fingerprint)

**Authentication:** `hmac.compare_digest` (constant-time); no raw key stored; identity = SHA-256[:16]

**Rate limiting:** in-process token bucket (replace with Redis for multi-replica)

**Gateway vs Agent Harness boundary:**
- Gateway: model execution, retry, routing, cost audit, SSE, structured output correction
- Agent Harness: tool orchestration, run state, permissions, task terminal state

---

### DeepSeek Harness Tool Plugin Design

**4 core concepts:**
- **Registry**: index of tool definitions by name
- **Plugin**: self-contained module contributing one capability; registers via Service, not Loop internals
- **Service**: named runtime capability (Tool Runtime, LLM, Agent capabilities)
- **Lifecycle**: waiting → loading → running → unloading

**Key rule:** Agent Loop is stable and never changes; all variation pushed into plugins

**4-layer extension points:**
- Before execution: permissions, approvals, sandboxing, parameter policy
- Execution wrapper: timeouts, retries, metrics
- After execution: result transformation, sensitive info interception
- Final observation: audit/trace (observes only, does not alter)

**Reversible registration:** whoever registers must call the returned `dispose()` on teardown

---

## Week 2: Tool Use Infrastructure

### 2-1: Function Calling and Tool Use

**3-role separation:**

| Role | Responsible For | Must NOT Do |
|------|----------------|-------------|
| Model | select tool, generate arguments, read results | decide permissions; execute directly |
| Tool Handler | complete one business operation | trust args are validated; manage Loop |
| Tool Runtime | validate, authorize, timeout, audit | define business permissions itself |

**`tool_call_id` is the correlation key:**
- Binds Tool Call in assistant message to Tool Result
- Two calls to same tool with different args → only ID disambiguates them
- Results may arrive out-of-order; ID is still correct
- Attach ID to each task at dispatch time (not after results arrive)

**Tool definition = contract with 3 sections:**
```python
@dataclass(frozen=True)
class ToolDefinition:
    # LLM-visible
    name: str; description: str; input_model: type[BaseModel]
    # Runtime-only
    output_model: type[BaseModel]; error_model: type[BaseModel]
    permission: str; risk: RiskLevel; timeout_seconds: float
    max_retries: int; idempotent: bool; handler: ToolHandler
    
    def to_model_tool(self) -> dict:  # only name, description, schema
```

**Schema trio:**
- Input Schema: model → Runtime (are args complete and valid?)
- Output Schema: business system → Agent (is result stable?)
- Error Schema: failure → recovery (what's the failure code? retryable?)

**Error codes:**
- `INVALID_ARGUMENT` → model can correct + retry
- `PERMISSION_DENIED` → stop, cannot bypass
- `TIMEOUT`/`UPSTREAM_ERROR` → retry only if idempotent
- `INVALID_OUTPUT` → engineering fault, stop
- `APPROVAL_REQUIRED` → needs explicit token before proceeding

**Trusted vs untrusted data sources:**
- Tool Call (model) → untrusted; must validate
- ExecutionContext (Harness) → trusted; from login state
- Tool Definition (engineer) → trusted; model cannot modify

**Plugin architecture:**
```python
class PluginContext:
    def register_tool(self, tool) -> Dispose: ...  # returns cleanup fn

class PluginManager:
    def load(self, plugin): ...
    def unload(self, plugin_name): ...  # calls all dispose() in reverse
```

**Parallel batch execution:**
```python
async def execute_bound(call, runtime, ctx) -> tuple[str, ToolResultMessage]:
    result = await runtime.execute(call, ctx)
    return call.id, result  # ID travels with coroutine

# Fan out, collect in arrival order, assert ID correlation
for task in asyncio.as_completed(tasks):
    call_id, result = await task
    assert result.tool_call_id == call_id
```

---

### 2-2: Tool Runtime

**Key distinctions:**

| Term | Meaning |
|------|---------|
| ToolDefinition | Complete contract (schema + governance + handler) |
| ToolRegistry | Catalogue by `(name, version)` |
| ToolSnapshot | Immutable `MappingProxyType` for one Agent turn |
| ToolRuntime | Execution layer with all governance checks |

**3-phase execute pipeline: `prepare → execute → finalize`**

**prepare:**
1. Lookup tool in snapshot → `TOOL_NOT_FOUND`
2. Re-check `enabled` live dict → `TOOL_DISABLED`
3. Validate args against `input_model` → `INVALID_ARGUMENT`
4. Check permission → `PERMISSION_DENIED`
5. `risk=="high"` and call.id not in `approved_call_ids` → `APPROVAL_REQUIRED`
6. Check dependencies health → `DEPENDENCY_UNAVAILABLE`

**execute:**
- `asyncio.wait_for(handler, timeout=timeout_s)`
- Retry only if `retry_on_timeout=True`; catch all exceptions → `EXECUTION_FAILED`

**finalize:**
- Validate output against `output_model` → `INVALID_OUTPUT`
- Write audit record
- Return `ToolResultMessage` with original `tool_call_id`

**Registry snapshot creation:**
```python
snapshot = registry.snapshot(
    routes={"create_ticket": "1.0.0"},  # name → version mapping
    enabled={"create_ticket": True}     # live mutable dict (checked again at invoke)
)
```

**5 common AI-generated Runtime errors to watch for:**
1. Snapshot bypass (reads Registry live instead of frozen snapshot)
2. Missing input validation (raw args to handler)
3. Permissions checked after execution
4. Trusting `approved` from model arguments
5. Missing `tool_call_id` propagation

**Parallel vs sequential:**
```python
# If any tool declares execution_mode="sequential" → run all in serial
# Otherwise → asyncio.gather
```

---

### 2-3: MCP (Model Context Protocol)

**MCP sits between Host and external services — does NOT replace Function Calling, Tool Runtime, or Agent Loop**

**3 MCP primitives:**
- Tool: callable with side effects (e.g., `get_order`)
- Resource: read-only context by URI (e.g., `policy://order-status`)
- Prompt: parameterized task template

**Call chain:** `Host → MCP Client → MCP Server → Tool execution`

**4 failure layers (keep separate):**
- Transport: network/subprocess failure → Client/Connection Manager
- Protocol: method not found, version mismatch → SDK/Adapter
- Tool: `is_error=True` from server → Runtime normalizes
- Business: `ok=False` result → Loop replans

**MCP Adapter pattern (key design):**
```python
async def discover_tools(client, server_id) -> dict[str, ToolDefinition]:
    for remote in (await client.list_tools()).tools:
        qualified_name = f"{server_id}_{remote.name}"  # prefix to prevent collisions
        
        async def handler(call_id, arguments, remote_name=remote.name):
            response = await client.call_tool(remote_name, arguments)
            return {"tool_call_id": call_id, **result_payload(response)}
        
        definitions[qualified_name] = ToolDefinition(name=qualified_name, ...)
```

**Result normalization:**
```python
def result_payload(result, max_chars=2_000) -> dict:
    if result.is_error: return {"ok": False, "code": "MCP_TOOL_ERROR", ...}
    value = result.structured_content or {"text": result.content[0].text}
    if len(json.dumps(value)) > max_chars: return {"ok": False, "code": "RESULT_TOO_LARGE"}
    return dict(value)
```

**Qualified names mandatory when multiple servers:**
- `orders_get_order`, `github_search_issues`, `filesystem_read_file`
- Server ID must be stable across restarts

**Transport choices:**
- `stdio`: local subprocess; trust boundary = executable + args + env vars
- `streamable HTTP`: team-shared remote server; needs auth, timeout, network boundary

**MCP Server design — 6 questions to answer:**
1. Exact granularity of capability?
2. Allowed parameter ranges?
3. What may model supply vs. must come from trusted session?
4. Stable error codes?
5. Which fields may appear in response?
6. Safe retry vs. potentially duplicated side effect?

---

### 2-4: Tool Governance

**Root problem (Luckin Coffee case study):** treating model's "candidate action" as an "execution permit"

**4 validation layers:**

| Layer | Question | Data source |
|-------|---------|-------------|
| Schema | Types, formats, ranges within contract? | `ToolDefinition.parameters_model` |
| Business Pre-check | Ownership, state, quota allow this? | Repository/Business API |
| Permission (RBAC) | Principal authorized for this tool? | `ExecutionContext` / IAM |
| Approval | User confirmed this specific action? | Approval service |

**ExecutionContext — trusted facts NEVER from model:**
```python
@dataclass(frozen=True)
class ExecutionContext:
    trace_id: str; user_id: str; tenant_id: str
    permissions: frozenset[str]; allowed_tools: frozenset[str]
    approval_id: str | None = None
    mode: PermissionMode = PermissionMode.DEFAULT
```

**Permission gate priority (fixed, non-overridable):**
`Hard Deny → Plan → Allowlist → RBAC → Business Pre-check → Forced Approval → Bypass → Normal Allow`

**Permission modes:**
- `default`: normal; low-risk actions may need confirmation
- `plan`: analysis only; all writes/Shell rejected
- `bypassPermissions`: skips low-risk confirmation; cannot bypass forced approval
- `dontAsk`: no user interaction; confirmation-required → deny

**Read vs Write retry semantics:**
- Read (idempotent) → bounded retry with exponential backoff
- Non-idempotent write timeout → return `TIMEOUT_UNKNOWN`, query real state; **never replay**
- After unknown write result: query by business ID or escalate to human

**Complete governance pipeline:**
```
before_tool_call:
  [1] Whitelist → [2] Pydantic validation (extra="forbid") → [3] Hard deny/enabled
  → [4] Plan mode → [5] RBAC → [6] Business pre-check → [7] Approval consume
  → PreparedCall

_execute:
  READ → _execute_with_recovery (retry if idempotent)
  WRITE → asyncio.Lock(tenant:resource) → _execute_with_recovery

after_tool_call:
  redact(content) → AuditSink.write() → ToolResult
```

**One-time approval token:**
```python
digest = SHA-256(tool_name + canonical_JSON(args))
# approve: store {digest, user_id, tenant_id, expires_at, used=False}
# consume: validate all fields + digest match, mark used=True
```
- If any arg changes after approval (e.g., amount), digest changes → old approval rejected

**Concurrent write serialization:**
```python
key = f"{ctx.tenant_id}:{args.order_id}"
lock = self._locks.setdefault(key, asyncio.Lock())
async with lock:
    return await self._execute_with_recovery(prepared, ctx)
```

**4 result views (never propagate raw handler result directly):**
- Handler raw → internal only
- Model view → status, business IDs (no tokens, passwords, stack traces)
- User view → what user is entitled to see
- Audit view → trace, tool call, principal, error code, digest (no full prompt, no raw data)

**Redaction:**
```python
SENSITIVE_KEY = re.compile(r"token|secret|password|authorization|api_?key", re.I)
# Also mask email addresses: re.sub(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", "***@***", value)
```

**Stable error codes → Agent Loop decisions:**
- `INVALID_ARGUMENT` → model corrects + retries
- `PERMISSION_DENIED` → stop; switch principal
- `APPROVAL_REQUIRED` → pause Loop; surface to UI
- `BUSINESS_RULE_DENIED` → replan or escalate
- `TIMEOUT_UNKNOWN` → query real state; do not replay

**Audit record must contain:**
- `trace_id`, `tool_call_id`, decision code, rule source, parameter digest (SHA-256)
- **Never log:** full prompts, raw customer data, Python tracebacks, API keys

**Batch execution scheduler:**
- Pure-read batches → `asyncio.gather` (concurrent)
- Any write in batch → sequential to preserve causal order

---

### 2-5: Project Evolution (Phase 2 Capstone)

**Complete governance pipeline (TypeScript/Node `pi` + Python backend):**

```
Model tool_calls
  → [pi layer] JSON Schema validation → INVALID_ARGUMENT
  → [Runtime.invoke()] fixed-order policy:
      tool lookup → arg validation → visibility → RBAC → run-mode → resource scope → approval gate
  → [runWithDeadline] Promise.race([handler(args, {signal}), deadline(timeoutMs)])
  → [AbortController.abort()] best-effort downstream cancellation
  → [Audit Sink] traceId, userId, tenantId, tool, args_digest, outcome
```

**`Promise.race` vs `AbortController`:**
- `Promise.race` = hard guarantee of timely local return (even if handler ignores signal)
- `AbortController` = best-effort cancellation signal to downstream; handler may ignore it

**Tool naming convention:**
- Internal: `coffee.brew`
- Model-facing: `coffee__brew` (dots → double underscores)
- Collision check at registration time → startup failure

**Dual-layer argument validation:**
- Layer 1 (pi/Runtime): validates model args before any side effect
- Layer 2 (Python service): re-validates at business boundary
- `beforeToolCall` hooks may modify args → Runtime re-validates after

**Layered retry (independent, no shared counters):**
```
Gateway (model calls): max_retries = 0 → Gateway owns model retry
Runtime (tool calls):  retryable=True + idempotent=True + maxRetries configured → Runtime owns tool retry
```

**Human approval state machine:**
`pending → approved → executing → consumed` (or `rejected` / `failed`)
- Bound to: user, tenant, tool name, tool_call_id (non-reusable)
- Model cannot mint valid approval tokens; system guarantees persistence + single-consumption

**Write timeout handling:**
- Return `status: "unknown"` (never success facade)
- Preserve trace; use idempotency key for safe recovery query

---

## Key Cross-Cutting Patterns

**ExecutionContext — always server-side, never from model:**
```python
ExecutionContext(user_id, tenant_id, permissions, approved_call_ids, trace_id)
```

**Tool result protocol:**
```json
{"ok": true, ...}        // success
{"ok": false, "code": "ERROR_CODE", "message": "..."}  // failure
```

**Model adapter pattern (week 1) mirrors Tool Runtime pattern (week 2):**
- Both use stable internal interfaces to absorb external differences
- Both prevent direct coupling between the Loop and vendor/tool specifics

**`tool_call_id` is always the correlation anchor** — from model output through Tool Result through message history

**Snapshot immutability principle:**
- Model and Runtime must use the same frozen snapshot
- Version switches happen before snapshot creation
- Enables auditing ("model saw v1 schema, Runtime executed v1 handler")
