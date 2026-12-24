# Knowledge Index

Quick topic-to-lesson lookup. When a question comes in, grep this file for the keyword, then open the linked lesson.

---

## Week 01 — Model API Fundamentals

### [1-2: LLM Unified Model Call Service](week01/1-2.md)
**Topics:** Chat Completions API, Responses API, messages array, output items, temperature, top_p, max_tokens, context window, token budget, structured output, JSON schema, Pydantic, failure classification, error codes, retry, exponential backoff, jitter, Provider Adapter, ModelAdapter, ModelRequest, ModelResult, finish_reason, OpenAI SDK, DeepSeek, OpenAI-compatible API, Harness responsibilities, retryable vs non-retryable errors, rate limit, context length exceeded, content filter

### [1-3: Streaming](week01/1-3.md)
**Topics:** SSE, Server-Sent Events, streaming, TTFT, time-to-first-token, latency, data plane, control plane, agent event stream, WebSocket, SSE vs WebSocket, RESTful create/subscribe/cancel, Harness 6-layer architecture, event schema, vendor chunk, SDK retries max_retries=0, run store, agent loop separation, low-latency forwarding, client reconnection, cancellation, cooperative cancel, forced cancel, cancel state machine, recovery strategies, transport resume, model retry, task resume, event store, PostgreSQL, Redis, checkpoint, error event protocol, FastAPI, streaming proxy

### [1-4: Prompt Engineering](week01/1-4.md)
**Topics:** prompt engineering, behavioral contract, system prompt, role definition, output style, few-shot examples, calibration, task decomposition, analyze-execute-check, prompt templates, Jinja2, StrictUndefined, prompt injection defense, injection attack, semantic versioning, prompt versioning, vague vs observable constraints, eval harness, promptUnitest, typeRender

### [1-5: Structured Output](week01/1-5.md)
**Topics:** structured output, JSON schema, Pydantic, validation, repair loop, self-correction, three tiers of output constraint, prompt-only, JSON mode, native structured output, json_schema, json_object, all-or-nothing validation, model_validator, field validator, cross-field validator, ValidationError, ValidationIssue, DecisionValidation, repair message, RepairAttempt, StructuredOutputFailure, cache, CachedAnswer, freshness, degradation, hard stop, schema design as business protocol, AgentDecision

### [1-6: LLM Gateway (Prototype)](week01/1-6.md)
**Topics:** LLM gateway, gateway, unified entry point, protocol isolation, provider adapter, structured output strategy, streaming proxy, prompt template management, retry, fallback, token tracing, cost tracing, latency tracing, in-memory tracing, FastAPI, single-file gateway, FakeProvider, acceptance scenarios, gateway invariants, string.Template, call tracing

### [1-7: Production LLM Gateway](week01/1-7.md)
**Topics:** production gateway, multi-file service, uv, pyproject.toml, model alias, logical model name, routing, priority routing, weighted round-robin, circuit breaker, fallback, retry policy, streaming architecture, structured output two-layer guarantee, Jinja2 sandbox, prompt versioning, usage ledger, SQLite, async ledger, token usage, cost, TTFT, retry count, authentication, API key, rate limiting, token bucket, Redis, multi-replica, OpenAI-compatible API, Docker, docker-compose, gateway vs harness boundary, testing strategy, conftest, ruff

### [DeepSeek: Harness Tool Plugin Design](week01/DeepSeek.md)
**Topics:** DeepSeek Harness, tool plugin, plugin architecture, Registry, Plugin, Service, Lifecycle, four-layer pipeline, extension points, pre-exec, wrapper, post-exec, observe, plugin-first design, agent engineer responsibilities, Harness comparison, pi 0830

---

## Week 02 — Tool Use Infrastructure

### [2-1: Function Calling & Tool Runtime](week02/2-1.md)
**Topics:** function calling, tool use, tool call, tool_call_id, tool definition, tool schema, OpenAI tool schema, three-role separation, model/harness/tool, function calling protocol, 6-step FC protocol, parallel tool calls, batch execution, tool selection, tool governance, execution invariants, plugin architecture, plugins.py, tool registration, ExecutionContext, user_id, tenant_id, permissions, trace_id, ToolRuntime, minimal tool loop, order schemas, search orders tool, input schema, output schema, error schema, error code semantics, trusted vs untrusted data

### [2-2: Tool Runtime v2](week02/2-2.md)
**Topics:** ToolDefinition, ToolRegistry, ToolSnapshot, snapshot immutability, three-phase execute, prepare, execute, finalize, registration phase, discovery phase, execution phase, two-stage enable/disable, ExecutionContext, error protocol, parallel execution, sequential execution, audit record, five engineering errors, AI-generated runtime bugs, version drift, permissions after execution, trusted approval source, tool runtime demo, invoke_many, pytest-asyncio

### [2-3: MCP](week02/2-3.md)
**Topics:** MCP, Model Context Protocol, MCP server, MCP client, MCP host, stdio transport, JSON-RPC 2.0, tool primitive, resource primitive, prompt primitive, qualified names, name collision, server_id prefix, double-underscore, result normalization, result_payload, tool_call_id correlation, four failure layers, protocol versioning, MCP adapter pattern, discover_tools, agent loop termination, mcp_server_v1, mcp_client_v1, mcp_host_v1, loop_v1, division of responsibility, MCP SDK vs host harness

### [2-4: Tool Governance](week02/2-4.md)
**Topics:** tool governance, controlled execution, candidate action, execution permit, whitelist, RBAC, role-based access control, Pydantic validation, arg validation, business pre-check, approval store, approval token, one-time token, SHA-256, asyncio.Lock, concurrent write, write serialization, result redaction, result projection, audit sink, audit trail, observability, prompt injection defense, sandbox, permission enforcement, tool_governance_v1, tool_governance_v2, governance invoke pipeline, three-phase lifecycle, dual whitelist, discovery-time vs execution-time

### [2-5: Agent Tool Runtime in Production](week02/2-5.md)
**Topics:** coding agent, production agent, timeout bug, Promise.race, AbortController, hard timeout, unknown status, write-op timeout, single platform model, agent-default, LiteLLM, max_retries=0, Gateway retry, Runtime retry, tool naming projection, dots to double-underscore, capability snapshot, dual-layer validation, pi layer, Python service layer, fixed-order policy pipeline, human approval, approval state machine, pending/approved/executing/consumed, tamper-evident token, MCP my-coffee, audit trace, traceId, agent run events, layered retry model

---

## Week 03 — Agent Loop, Planning, and Continuous Execution

### [3-1: Agent Loop — Continuous Execution for Complex Tasks](week03/3-1.md)
**Topics:** Agent Loop, LoopGuard, max turns, repeated action detection, duplicate action fingerprint, SHA-256 fingerprint, action canonicalization, evidence-based completion, FINAL_REJECTED, follow-up injection, completion contract, ReAct, observe-reason-act, tool result, pi runAgentLoop, beforeToolCall, afterToolCall, prepareNextTurn, shouldStopAfterTurn, AbortSignal, cancellation, DemoToolRuntime, ExecutionContext, path boundary, artifact boundary, resolveWithin, isWithin, ManagedToolResult, modelView, structured trace, TraceEvent, toolCallId, run_id, COMPLETED, MAX_TURNS_EXCEEDED, REPEATED_ACTION, ABORTED, MODEL_ERROR, list_files, search_code, read_file, write_file, codebase agent, login_demo, TypeBox, sequential execution

### [3-2: Planning — Structured Sub-Goals, Evidence, and Dynamic Revision](week03/3-2.md)
**Topics:** planning, Plan, PlanStep, PlanStore, EvidenceStore, PlanningSession, evidence, artifactVersion, StepStatus, pending, in_progress, completed, blocked, skipped, failed, EvidenceKind, tool evidence, test evidence, diff evidence, inspection evidence, successCriteria, objective, dependsOn, readySteps, plan revision, RevisionRequest, expectedVersion, maxRevisions, PLAN_STEP_NOT_READY, PLAN_SKIP_REQUIRES_REWIRE, PLAN_COMPLETION_REQUIRES_EVIDENCE, PLAN_UNKNOWN_EVIDENCE, PLAN_EVIDENCE_STEP_MISMATCH, PLAN_EVIDENCE_STALE, PLAN_COMPLETION_REJECTED, PLAN_DEPENDENCY_CYCLE, PLAN_VERSION_CONFLICT, PLAN_MAX_REVISIONS_EXCEEDED, PLAN_STEP_REQUIRED, CompletionContract, createCodeUnderstandingContract, createLoginFixContract, planning-prompt, renderPlanSnapshot, plan gate, governed tools, planStepId, dynamic planning, one-shot planning, atomic revision, candidate copy, StepVerifier, plan tools, create_plan, get_plan, update_plan_step, revise_plan, login-fix, session-policy.ts, apply_patch, run_test

### [3-3: State Machines and Checkpoints](week03/3-3.md)
**Topics:** task state machine, step execution records, Checkpoint, atomic persistence, checksum, workspace digest, session continuation, JSONL journal, runAgentLoopContinue, beforeToolCall, afterToolCall, steering, AbortSignal, cancellation, graceful pause, suspended, waiting_approval, patchHash, APPROVAL_STALE, unknown outcome, inspect before resume, independent replay, failure history, persistent budget, recovery acceptance tests

### [3-4: Sandbox and Execution Boundaries](week03/3-4.md)
**Topics:** Sandbox, execution boundary, pi-sandbox, filesystem policy, network policy, effective permissions, global and project configuration, sandboxUserShell, protected files, MCP execution location, OpenSandbox, Docker, ConnectionConfig, host marker, result retrieval, sandbox cleanup, resource limits, timeout, process cancellation, symbolic links, fail closed, external side effects, audit

### [3-5: Agent Harness - Completing a Code Change End to End](week03/3-5.md)
**Topics:** Harness, Model plus Harness, context and state, ToolOutcome, evidence freshness, content fingerprints, verificationDigest, latest test attempt, Completion Contract, target boundary regression, process groups, test-process, cancel versus pause, resume reconciliation, unknown writes, no-progress budget, handwritten Messages API loop, tool_use_id, tool_result, prompt caching, EagerDispatcher, commerce-agents, merchant changes, provenance, guardrails, host approval, staging, ChangeLedger, loop completion versus business completion, duplicate writes, lost responses

---

## Quick Lookup by Theme

| Theme | Lessons |
|---|---|
| LLM API calls | 1-2 |
| Chat Completions vs Responses API | 1-2 |
| Streaming / SSE | 1-3 |
| Prompt design | 1-4 |
| Structured output / JSON / Pydantic | 1-2, 1-5 |
| Retry / error handling | 1-2, 1-3, 1-6, 1-7 |
| LLM Gateway | 1-6, 1-7 |
| Circuit breaker / routing / fallback | 1-6, 1-7 |
| Tool calling / function calling | 2-1, 2-2 |
| Tool Runtime | 2-1, 2-2, 2-5 |
| ExecutionContext | 2-1, 2-2, 2-4 |
| MCP | 2-3, 2-5 |
| Tool Governance / RBAC / approval | 2-4, 2-5 |
| Audit / observability | 2-2, 2-4, 2-5 |
| Agent loop pattern | 1-1, 2-1, 2-3, 3-1 |
| Plugin architecture | DeepSeek, 2-1 |
| Timeout / cancellation | 1-3, 2-5, 3-1, 3-3, 3-4, 3-5 |
| LoopGuard / stop conditions | 3-1, 3-2 |
| Planning / sub-goals / evidence | 3-2 |
| Plan revision / dynamic planning | 3-2 |
| Completion contract | 3-1, 3-2, 3-5 |
| Dead loop detection | 3-1 |
| ReAct pattern | 3-1 |
| Task state / checkpoints / resume | 3-3, 3-5 |
| Human approval / stale authorization | 2-4, 3-3, 3-5 |
| Sandbox / execution boundaries | 3-4 |
| Harness / end-to-end verification | 3-5 |
| Evidence freshness / latest test results | 3-2, 3-5 |
| Unknown outcomes / duplicate side effects | 3-3, 3-4, 3-5 |
| Commerce / staging / provenance | 3-5 |


## Additional lessons by week

### Week 03

- [3-6 — Release approvals with LangGraph](week03/3-6.md)
- [3-7 — Delivering a recoverable Codebase Agent](week03/3-7.md)

### Week 04

- [4-1 — Context engineering for each model call](week04/4-1.md)
- [4-2 — Working memory and agent state](week04/4-2.md)
- [4-3 — Long-term project memory with OKF](week04/4-3.md)
- [4-4 — Retrieval-augmented generation and evidence checks](week04/4-4.md)
- [4-5 — Maintaining an LLM wiki](week04/4-5.md)
- [4-6 — Adding memory and retrieval to the Codebase Agent](week04/4-6.md)

### Week 05

- [5-1 — Choosing and coordinating subagents](week05/5-1.md)
- [5-2 — Delegation contracts and evidence arbitration](week05/5-2.md)
- [5-3 — Building and testing reusable skills](week05/5-3.md)
- [5-4 — Evaluating complete agent tasks](week05/5-4.md)
- [5-5 — Delivering an evaluation platform with skills and agents](week05/5-5.md)

### Week 06

- [6-1 — Private model serving with vLLM](week06/6-1.md)
- [6-2 — Caching, batching and model routing](week06/6-2.md)
- [6-3 — Tracing and replaying a sales assistant](week06/6-3.md)
- [6-4 — Monitoring agents with Prometheus and Grafana](week06/6-4.md)
- [6-5 — Versioning, canary releases and rollback](week06/6-5.md)
- [6-6 — Production engineering for an agent platform](week06/6-6.md)

### Week 07

- [1-1 — DeerFlow request and run lifecycle](week07/1-1_%E8%AF%B7%E6%B1%82%E5%85%A5%E5%8F%A3%E4%B8%8E%E8%BF%90%E8%A1%8C%E7%94%9F%E5%91%BD%E5%91%A8%E6%9C%9F.md)
- [1-2 — DeerFlow lead agent factory and tool assembly](week07/1-2_%E4%B8%BBAgent%E5%B7%A5%E5%8E%82%E4%B8%8E%E5%B7%A5%E5%85%B7%E7%BB%84%E8%A3%85.md)
- [1-3 — DeerFlow middleware and context management](week07/1-3_%E4%B8%AD%E9%97%B4%E4%BB%B6%E7%AE%A1%E9%81%93%E4%B8%8E%E4%B8%8A%E4%B8%8B%E6%96%87%E6%B2%BB%E7%90%86.md)
- [1-4 — DeerFlow sandbox execution and isolation](week07/1-4_%E6%B2%99%E7%AE%B1%E6%89%A7%E8%A1%8C%E4%B8%8E%E5%AE%89%E5%85%A8%E8%BE%B9%E7%95%8C.md)
- [1-5 — DeerFlow subagents and reusable skills](week07/1-5_%E5%AD%90Agent%E5%8D%8F%E4%BD%9C%E4%B8%8ESkills%E5%A4%8D%E7%94%A8.md)
- [1-6 — DeerFlow persistence, checkpoints and safe recovery](week07/1-6_%E6%8C%81%E4%B9%85%E5%8C%96%E3%80%81%E6%A3%80%E6%9F%A5%E7%82%B9%E4%B8%8E%E8%BF%90%E8%A1%8C%E6%81%A2%E5%A4%8D.md)
- [1-7 — Extending DeerFlow through plugins](week07/1-7_DeerFlow%E6%8F%92%E4%BB%B6%E6%89%A9%E5%B1%95%E6%9C%BA%E5%88%B6.md)
- [1-8 — Evaluating DeerFlow changes for release](week07/1-8_%E5%BB%BA%E7%AB%8BAgent%E8%AF%84%E4%BC%B0%E4%BD%93%E7%B3%BB.md)
