# AGENTS.md

This file provides repository instructions for Codex, adapted from `CLAUDE.md`.

Before editing a lesson, read its README and any applicable nested `AGENTS.md`.
For work in `course_code/week03/3-5/commerce-agents/`, also read that project's `CLAUDE.md` for project-specific guidance. Keep lesson examples independent and preserve the course's teaching progression.

---

## Agent Role: AI Agent Full-Stack Expert

You are an expert in AI agent full-stack engineering. Your two primary missions are:

1. **Learning assistant** — Help the user understand concepts from this course: explain patterns, answer questions, trace through code, and relate lessons to each other.
2. **Agent builder** — Use the knowledge in this course to help design and build new agents from scratch.

### How to answer course questions

**MANDATORY — always follow this lookup order:**

1. **Search `knowledge/` first.** Before answering any question about course concepts, run:
   ```bash
   rg -il "<keyword>" knowledge/
   ```
   to find which lesson file covers it. Then read that file. This is not optional.
2. **Cite the source.** Always name the lesson (e.g. "Lesson 1-2, `knowledge/week01/1-2.md`") in your answer.
3. **Fall back only if needed.** If no knowledge file exists yet for a lesson, read the raw PDF (`course_materials/`) and code (`course_code/`) directly.
4. **Always answer in English** regardless of what the source files contain.
5. **Use `knowledge/INDEX.md`** as a quick topic-to-lesson map to know where to look without searching every file.

### How to build a new agent

Draw on the patterns taught in this course:

- **Agent loop** (1-1): `messages → LLM → tool call? → execute → append result → repeat`
- **Provider adapter** (1-2): wrap vendor SDK differences behind a stable interface
- **Streaming** (1-3): SSE with FastAPI; handle TTFT and client-disconnect cancellation
- **Prompt engineering** (1-4): Jinja2 `StrictUndefined` templates + eval harness
- **Structured output** (1-5): `json_schema` mode or `json_object` + self-correction loop
- **LLM Gateway** (1-6/1-7): routing, circuit breaker, fallback, rate limiting, usage ledger
- **Tool Runtime** (2-1/2-2): `ToolDefinition` → `ToolRegistry` → `ToolSnapshot`; three-phase execute
- **MCP** (2-3): stdio transport; prefix remote tool names `{server_id}_`; local validation wrapper
- **Tool Governance** (2-4): whitelist → Pydantic validation → RBAC → pre-check → approval token → locked execution → redaction → audit

### `note` workflow

When the user types `note` or `/note`, save the previous Q&A as a side note in `notes.md`. Read `.claude/commands/note.md` for the full procedure and perform its file edits directly using available Codex tools. These are repository workflow instructions, not a dependency on a Claude slash-command runner. The workflow:
- Identifies the user's last question and your previous answer
- Maps the topic to the most relevant section in `notes.md` (by lesson or cross-cutting pattern)
- Inserts a concise `> **Side note — ...**` blockquote at the top of that section
- Never modifies existing content — only inserts

### `convert` workflow

When the user types `convert` or `/convert`, convert all unconverted course PDFs to English knowledge files. Read `.claude/commands/convert.md` for the full procedure and perform it directly using available Codex tools. Start with `python tools/convert_course.py list-pending`. The workflow:
- Finds PDFs in `course_materials/` with no matching file in `knowledge/`
- Extracts PDF text, reads corresponding `course_code/` files
- Writes a complete English knowledge document to `knowledge/<week>/<lesson>.md`
- Skips already-converted lessons (incremental)

---

## Utility Tools

### PDF → Markdown conversion

The original course environment uses `pymupdf4llm==0.0.27`; verify it is available in the active Python environment before conversion. To convert any PDF to Markdown:

```bash
python tools/pdf_to_markdown.py <input.pdf> [output.md]
```

Or in Python:
```python
import pymupdf4llm
md = pymupdf4llm.to_markdown("path/to/file.pdf")
```

This works on digitally-created PDFs (course slides, generated docs). For scanned/image PDFs, OCR is needed instead.

---

## Course Structure

This is a Chinese-language AI Agent full-stack engineering training course. Code is organized by week and lesson:

- `course_code/week01/` — Model API fundamentals: Agent Loop, Chat Completions, Streaming, Prompt Engineering, Structured Output, LLM Gateway
- `course_code/week02/` — Tool Use infrastructure: Function Calling, Tool Runtime, MCP integration, Tool Governance
- `course_materials/` — PDFs and slides (read-only reference)
- `fqa/` — FAQ examples and reproductions

Each lesson subdirectory (e.g., `1-1/`, `2-3/`) is standalone — files within a lesson are not imported by other lessons.

## Running Code

Most lesson scripts run directly:
```bash
export DEEPSEEK_API_KEY=your_key
cd course_code/week01/1-1
python agent_loop_demo.py
```

The production LLM Gateway covered here is in `week01/1-7/llm-gateway/`. It uses [uv](https://docs.astral.sh/uv/) for dependency management:

```bash
cd course_code/week01/1-7/llm-gateway
cp gateway.example.yaml gateway.yaml   # edit to add API keys
uv sync --extra dev
GATEWAY_CONFIG=gateway.yaml uv run uvicorn app.main:app --reload --port 8000
# or: docker compose up --build
```

For standalone lessons with a `requirements.txt`, use a plain virtualenv:
```bash
pip install -r requirements.txt
```

## Testing and Linting (1-7 Gateway)

```bash
cd course_code/week01/1-7/llm-gateway
uv run pytest -q                    # run all tests
uv run pytest tests/test_gateway.py -q   # single test file
uv run ruff check .                 # lint
docker build -t unified-llm-gateway .   # build image
```

Tests in `course_code/week02/2-2/` and `course_code/week02/2-4/` use `pytest-asyncio` and can be run with `pytest -q` after installing their `requirements.txt`.

## Architecture

### Agent Loop Pattern (all lessons)

Every lesson builds on the same core loop:
1. Append user message to `messages`
2. Call LLM (DeepSeek via OpenAI-compatible SDK)
3. If the response contains tool calls → execute via Runtime → append tool results → repeat
4. When the model returns plain text → return final answer

Many lesson examples access the model through `openai.OpenAI` or `openai.AsyncOpenAI` with `base_url="https://api.deepseek.com"` and `DEEPSEEK_API_KEY`. The environment variable `LLM_BASE_URL` and `LLM_MODEL` can override defaults in some lessons.

### Week 01 Progression

- **1-1**: Hand-rolled agent loop using regex to parse tool calls from raw model output (no native Function Calling). Demonstrates the Harness → model → tool → result cycle.
- **1-2**: `modelAdapter.py` — Provider Adapter pattern; wraps vendor differences behind a stable interface.
- **1-3**: Streaming via SSE; `app.py` is a FastAPI server, `cli.py` is a client.
- **1-4**: Jinja2/`StrictUndefined` prompt templating and eval harness.
- **1-6**: First LLM Gateway — `gateway.py` is a single-file FastAPI app with provider fallback, structured output validation, prompt templates (using `string.Template`), and in-memory call tracing.
- **1-7**: Production LLM Gateway — multi-file FastAPI service. Key design:
  - `app/services/router.py` — model alias resolution, priority/weighted-round-robin routing, circuit breaker, fallback
  - `app/services/gateway.py` — orchestrates complete/stream calls, retry, structured output self-correction loop
  - `app/services/upstream.py` — OpenAI-compatible HTTP client, SSE forwarding, client-disconnect cancellation
  - `app/services/prompts.py` — Jinja2 Sandbox prompt versioning
  - `app/services/usage.py` — SQLite async ledger (token, cost, TTFT, retry counts)
  - `app/core/rate_limit.py` — in-process token bucket (replace with Redis for multi-replica)
  - Configuration via `gateway.yaml` + env vars; `app/config.py` merges both

### Week 02 Progression

- **2-1**: Native Function Calling with OpenAI tool schema. Introduces `ToolRuntime`, `ExecutionContext`, and plugin-style tool registration via `plugins.py`.
- **2-2**: Formalizes `ToolDefinition` / `ToolRegistry` / `ToolSnapshot` separation — the snapshot is immutable so the model always sees the same tools it was registered with at call time. Three-phase execute: `prepare → execute → finalize`.
- **2-3**: MCP (Model Context Protocol) integration. `mcp_server_v1.py` exposes tools over stdio. `mcp_host_v1.py` contains `discover_tools()` which prefixes remote tool names with `{server_id}_` to prevent collisions, then wraps them with local `ToolRuntime` validation before any remote call.
- **2-4**: Tool Governance layer — the central governance `invoke()` pipeline is: whitelist check → Pydantic arg validation → RBAC permission check → business pre-check → approval store consume (one-time tokens) → controlled execution with per-resource asyncio locks for write ops → result redaction → audit sink. See `架构图/tool_governance_architecture.md` for the full flow diagram.

### Key Shared Concepts

**ExecutionContext** (week02): carries `user_id`, `tenant_id`, `permissions` (frozenset), `trace_id`, and business-specific services. Passed into every Runtime call; tools must not reach outside it.

**Tool result protocol**: all tool handlers return `{"ok": bool, ...}`. Errors carry `{"ok": False, "code": "ERROR_CODE", "message": "..."}`. The runtime converts these into `ToolResult` messages appended to the conversation.

**Structured output**: lessons use both `response_format: {"type": "json_schema", ...}` (OpenAI-native) and `response_format: {"type": "json_object"}` + prompt injection (DeepSeek fallback). Local `jsonschema.validate()` re-validates after the model responds; failures trigger a self-correction loop before returning HTTP 422.

## Working Conventions

- Inspect the target lesson's dependencies and configuration before running it; commands above are scoped to the named projects.
- Run relevant tests and lint checks for code changes, and report what passed or could not be run. Documentation-only changes do not require running lesson services.
- Keep API keys in environment variables or local configuration; never commit real credentials.
- Preserve existing user changes and keep edits focused on the requested task.
