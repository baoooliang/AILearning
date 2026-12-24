# Lesson: DeepSeek Harness Tool Plugin Design

> **Note:** There are no accompanying code files for this lesson. It is a conceptual/architectural lesson delivered entirely through slides (PDF). The source PDF is located at `course_materials/week01/DeepSeek Harness 的工具插件化设计.pdf`.

---

## Overview

This lesson introduces the **DeepSeek Harness**, an open-source Agent Harness released by DeepSeek AI, and explains how its plugin-first architecture solves the problem of adding tools and governance capabilities without modifying the core Agent Loop. Rather than building new models or Function Calling APIs, the Harness provides an engineering framework ("runtime shell") that cleanly separates what the model decides from what the runtime executes. Understanding this design is essential for building maintainable, extensible, and auditable AI agent systems.

---

## Core Concepts

### 2.6.1 What Is DeepSeek Harness?

- DeepSeek Harness is an open-source **Agent Harness** (not a new model and not a Function Calling API) from [DeepSeek AI](https://github.com/deepseek-ai/deepseek-harness), currently in developer preview.
- The Harness acts as the **"runtime shell"** for an Agent:
  - **The model** decides what it wants to do next.
  - **The Harness** provides what it currently can do, and controls how each step is executed.
- The fundamental separation of concerns is: _model = decision_, _harness = execution_.

---

### 2.6.2 How Does DeepSeek Harness Compare to Other Frameworks?

The lesson provides a comparison table across three reference points: `pi 0830` (a lightweight, composable Agent loop SDK), `DeepSeek Harness`, and common application-level Agent frameworks (e.g., LangGraph, LlamaIndex).

| Dimension | pi 0830 | DeepSeek Harness | Common App-Level Agent Frameworks |
|---|---|---|---|
| **Primary focus** | Lightweight, composable model calls and Agent Loop | Plugin-first Agent runtime platform | Rapid construction of fixed Workflows or Agent applications |
| **Tool extension** | Register tools via `registerTool()`; use pre/post-execution events to extend behavior | Plugins register tools through `ctx.toolsService` | Tools are typically passed in as a list or node at initialization |
| **Core Loop** | Source is centralized; easy to directly understand call and return-value ordering | Runtime capability is composed through plugins and events; emphasizes replaceability and assembly | The Loop or Workflow is usually pre-defined by the framework |
| **Dependency handling** | Extensions use the host-provided API and context | Plugins declare the Services they need; if a dependency is not ready, the plugin waits to load | Usually manually ensured by application startup code |
| **Unloading and cleanup** | Extensions follow the session or host lifecycle | Registration behaviors belong to a plugin's Fiber; unregistered automatically on teardown | Startup and registration are commonly considered; dynamic unloading is rarely discussed |
| **Most valuable thing to study** | Agent Loop, Tool Call, Tool Result, and Hook ordering | Service, dependency, lifecycle, and reversible registration | Business process modeling and rapid delivery |

**Key insight from the comparison:** DeepSeek Harness uniquely emphasizes _reversible registration_ and _lifecycle management_, making it the most instructive framework for understanding production-grade tool governance.

---

### 2.6.3 Four New Concepts

The lesson identifies four Harness mechanisms that Agent engineers must understand:

1. **Tool definition is decoupled from the Agent Loop** — adding a new tool does not require modifying the loop.
2. **Plugins obtain capabilities through Services** — they do not directly access Harness internals.
3. **Every registration must be reversible** — whoever registers a capability is responsible for cleaning it up.
4. **Permissions, Sandboxing, timeouts, and Tracing are applied through stable extension points** — the same control mechanism covers many tool types.

#### The Four Core Concepts Defined

| Concept | Think of it as... | Problem it solves |
|---|---|---|
| **Registry** | An index that stores tool definitions by name | When a Tool Call arrives, where does the Runtime look to find the tool? |
| **Plugin** | A self-contained module that contributes one capability to the Harness | When adding a tool or governance capability, how do we avoid modifying the core Loop? |
| **Service** | A named runtime capability that the Harness provides for plugins to use | How does a plugin obtain access to the Tool Runtime, LLM, or Agent capabilities? |
| **Lifecycle** | The process a plugin goes through: waiting → loading → running → unloading | What happens when a dependency is not ready? Who cleans up resources on teardown? |

---

## Architecture / Design Patterns

### The Four-Layer Full Pipeline

The lesson concludes by describing the complete execution chain as four layers. Every tool invocation passes through all four:

```
+--------------------------------------------------+
|  Layer 1: Tool Definition & Registry             |
|  (Tool schemas registered by plugins via Service)|
+--------------------------------------------------+
                       |
                       v
+--------------------------------------------------+
|  Layer 2: Agent Loop (model decision)            |
|  (Model issues Tool Call; Loop routes it)        |
+--------------------------------------------------+
                       |
                       v
+--------------------------------------------------+
|  Layer 3: Extension Points / Governance          |
|  Pre-exec → Wrap → Post-exec → Observe           |
+--------------------------------------------------+
                       |
                       v
+--------------------------------------------------+
|  Layer 4: Tool Result & Audit                    |
|  (Result appended to conversation; Trace logged) |
+--------------------------------------------------+
```

### Extension Points and Responsibility Assignment

The Harness provides four distinct positions where behavior can be intercepted, each with a specific intended use:

| Extension position | What belongs here | Why not write this into each tool directly? |
|---|---|---|
| **Before execution** | Permissions, approvals, Sandboxing, parameter policy | The same rule needs to cover many different tool types |
| **Execution wrapper** | Timeouts, retries, Metrics | Needs to cover the complete execution duration |
| **After execution** | Result transformation, sensitive information interception | The business result must exist before you can judge it |
| **Final result observation** | Audit, Trace, statistics | Only observes the authoritative result; does not alter it |

### Plugin-First Design Pattern

```
Harness Core Loop  (never modified)
        |
        | uses
        v
  Service Layer  (Harness-provided named capabilities)
        |
        | injected into
        v
    Plugin  (self-contained, registers & deregisters cleanly)
        |
        | registers tools into
        v
    Registry  (named index of tool definitions)
        |
        | looked up by
        v
  Tool Runtime  (executes with extension-point governance)
```

The critical design rule: **the Agent Loop is stable and never changes.** All variation is pushed into plugins, which declare their dependencies (Services) and manage their own lifecycle.

---

## Key Takeaways

- **Separation of concerns is the foundation.** The model decides; the Harness executes. Tool definitions live in a Registry, not in the loop itself, so the loop never changes when tools change.

- **Plugin-first architecture enables safe extensibility.** New tools and governance rules are added as self-contained plugins that register through Services, not by patching the core loop or adding special cases.

- **Reversible registration is a first-class requirement.** Every registration has an owner (the plugin's Fiber), and teardown is automatic. This prevents resource leaks and undefined state during dynamic reconfiguration.

- **Extension points create a stable governance layer.** Pre-execution (permissions/approvals), execution wrapper (timeouts/retries), post-execution (result redaction), and final observation (audit/trace) each have a dedicated, reusable position in the pipeline — avoiding copy-pasted governance logic inside every tool.

- **Seven responsibilities belong to the Agent engineer** (not the framework): (1) decompose business capability into tools with clear boundaries; (2) write schemas the model can understand and programs can validate; (3) inject identity and permissions from a trusted context; (4) distinguish retriable errors from non-repeatable side effects; (5) guarantee illegal, unauthorized, and unapproved calls never execute; (6) ensure every call can be recovered, explained, and audited through Tool Result and Trace; (7) assemble tools and governance in a plugin-based way while keeping the Agent Loop stable.

---

## Practice Questions

1. **What is the architectural role of the Harness Registry, and why does decoupling tool definitions from the Agent Loop matter for maintainability?**
   - Consider: what changes (and what does not change) when a new tool is added to a Harness-based system versus a system where tools are hard-coded inside the loop.

2. **A teammate proposes writing permission checks directly inside each tool handler for simplicity. Using the Harness extension-point model, explain why this is problematic and what the correct alternative is.**
   - Consider: what happens when the same permission rule needs to apply to 20 different tools, and who is responsible for keeping it consistent.

3. **Explain what "reversible registration" means in the context of the Plugin Lifecycle, and describe a scenario where ignoring this property would cause a bug in a long-running Agent.**
   - Consider: what happens if a plugin registers a tool but is unloaded (due to an error or reconfiguration) without cleaning up that registration.
