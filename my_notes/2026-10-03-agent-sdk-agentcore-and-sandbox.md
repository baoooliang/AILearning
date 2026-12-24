# Review notes: agent architecture, Claude Agent SDK, and AWS AgentCore

Date: 2026-10-03  
Updated: 2026-10-04 — added follow-up explanations about Harness configuration, tools, memory, and loop ownership.  
Scope: consolidated summary of today's discussion, with corrections incorporated rather than preserving every intermediate explanation.

Code fragments illustrate integration points. They have not been deployed or integration-tested against AWS. Product options, console labels, SDK versions, and service availability can change; consult the linked official documentation before implementation.

## 1. The main distinctions

| Component | What it does | Example |
|---|---|---|
| Model | Reasons over supplied context and proposes responses or tool calls | Claude |
| Agent harness | Coordinates the model loop, context, tools, state, and controls | Claude Agent SDK's runtime; AgentCore Harness |
| Hosting runtime | Runs the agent application | AgentCore Runtime; an application deployed on ECS |
| Sandbox | Limits what executing code can access | An isolated container or microVM with configured permissions |
| Session history | Records the exchanges and tool interactions in a conversation | SDK transcript; AgentCore Memory events |
| Long-term memory | Retains useful information across conversations | Preferences, facts, summaries, experiences |
| Workspace storage | Holds uploaded files, working files, and generated artifacts | Persistent filesystem; S3 objects |
| Website backend | Connects authenticated users and conversations to agent execution | Your application API |

“Agent OS” is a useful analogy for the reusable machinery around a model. It is not literally an operating system. A harness may supply much of that machinery; the application supplies domain instructions, tools, permissions, and business rules.

Course connection: [Lesson 3-5: Agent Harness](../knowledge/week03/3-5.md) explains **Agent = Model + Harness**. Its loop is `model → loop → runtime → tool/sandbox → result → loop`.

## 2. Relating this to Kiro, Pi, Claude Code, and Codex

Your familiar workflow is: configure an agent with instructions, SOPs, skills, and tools, then launch its CLI. The framework supplies the generic loop and context handling.

The same approach can power a website. Replace the terminal-facing interface with an application interface that accepts messages and streams results. The agent engine can remain a reusable framework.

Pi in the course occupies a similar broad category of agent machinery, but these products are not identical in features or interfaces. The course uses Pi's generic loop and adds application-specific governance, planning, checkpoints, and evidence checks.

Two important distinctions:

- A Markdown SOP guides the model. A mandatory rule needs enforcement in the application or tool layer.
- Context compression keeps a conversation manageable. It does not automatically create a durable, searchable, cross-conversation memory system.

For example, “ask before submitting an order” should also be checked by the order-submission tool against a recorded approval. See [Lesson 2-4: Tool Governance](../knowledge/week02/2-4.md).

## 3. What happens when a user messages a website agent?

```text
Browser
  → Website backend: authenticate user, identify conversation
  → Start or resume an agent run
  → Harness prepares model context and tool definitions
  → Model returns text or structured tool calls
  → Tool runtime validates and executes calls
  → Results become model context and application state
  → Repeat until completion, a limit, failure, or required user input
  → Stream or return the result to the browser
```

The implementation need not dedicate an OS thread to every conversation. Async handlers, queues, and workers can coordinate runs. Persistent conversations do not require permanently running processes.

The model input can contain instructions, the current request, relevant history, retrieved memory, and tool schemas. Large skill documents and memory collections can be loaded when relevant instead of being inserted in full every turn.

Modern tool use generally returns structured calls with names, arguments, and identifiers. Do not assume the loop searches arbitrary text for the keyword `Action`. Tool results are correlated with the call IDs and sent back using the provider's message protocol; literal `Observation` tags are not universally required.

Reading memory is an action in the broad sense, but it does not necessarily require a shell or sandbox. A trusted backend tool can query S3 or a database directly. Shell commands can be routed to an isolated execution environment.

No more tool calls means the model has ended its turn. Business completion may additionally require successful checks and evidence.

Course references: [Lesson 2-1: Function Calling](../knowledge/week02/2-1.md), [Lesson 3-1: Agent Loop](../knowledge/week03/3-1.md), and [Lesson 3-5: Harness](../knowledge/week03/3-5.md).

## 4. Sandbox runtime and Linux enforcement

A sandbox runtime is software that creates and manages a restricted execution environment: it launches processes, configures filesystem/network access, applies resource limits, and collects results.

A JSON policy is input to that software; Linux does not interpret the JSON directly.

```json
{
  "enabled": true,
  "sandboxUserShell": true,
  "allowBrowserProcess": false,
  "filesystem": {
    "denyRead": ["/Users", "/home", "/root"],
    "allowRead": ["./src"],
    "allowWrite": ["./artifacts"],
    "denyWrite": ["./src", "./secrets", "./.pi"]
  }
}
```

The sandbox implementation resolves paths and precedence, then applies its supported restrictions. Do not treat this example as a portable Linux configuration or assume that `allowRead` necessarily denies every unlisted path.

In the Pi sandbox discussion, built-in file tools and shell execution have different enforcement paths: application checks can guard file tools, while the shell sandbox on Linux uses Bubblewrap and mount isolation. Read-only mounts and hidden paths are examples of kernel-enforced boundaries. Other implementations may use seccomp or Landlock; those are not interchangeable mechanisms.

For multiple threads/processes, establish the boundary before starting the workload so descendants inherit the applicable restrictions. Do not assume restricting one existing thread retroactively restricts every sibling: behavior depends on the specific mechanism. Existing file descriptors, mounted resources, and privileged capabilities also matter.

A conceptual container layout is:

```text
/workspace/src        read-only input
/workspace/artifacts  writable output
/workspace/tmp        temporary scratch space
Host secrets          not exposed to the workload
```

Read-only mounting prevents writes; it does not prevent reads. Network access and credentials require their own controls. Remote MCP tools execute wherever the MCP server runs, not automatically inside the caller's sandbox.

Course reference: [Lesson 3-4: Sandbox and Execution Boundaries](../knowledge/week03/3-4.md).

## 5. Docker, uploads, volumes, and recovery

### When to create and reuse a sandbox

A common design allocates a sandbox for a logical task or conversation and reuses it while that work is active. It need not create a new container for every user message or tool call. The appropriate lifetime depends on the application.

### Where uploaded files and memory live

For an uploaded file, one useful design is:

```text
Upload → durable original in S3 → selected working copy in sandbox
                                      ↓
                                generated outputs → S3
```

Long-term memories in S3 or a vector database do not need to be mounted wholesale. A backend retrieval tool can return only relevant text. The agent can also receive selected files in its workspace when file-based processing is useful.

### Containers and volumes have different lifecycles

Containers provide execution; volumes provide storage. A persistent volume can outlive a container, depending on its configuration. A container's writable layer is lost when that container is removed. A process crash alone does not necessarily delete the container or its files.

Persistence is not the same as backup: overwrites and deletions can affect persistent data too. Recovery may require separate snapshots, artifact storage, and database checkpoints.

In AWS terminology:

| Concept | AWS mapping |
|---|---|
| Packaged application image | Image stored in ECR |
| ECS execution unit | ECS task, which can contain one or more containers |
| Shared persistent filesystem | EFS |
| Block storage | EBS, with attachment/lifecycle rules depending on deployment |
| Durable objects and artifacts | S3 |
| Run state and ownership | Application database |

An ECS task is not exactly synonymous with one container. Also, do not assume every ECS-mounted EBS volume survives task termination; verify the chosen lifecycle settings.

After a crash, restoring files does not prove which external actions completed. Inspect uncertain writes before retrying them to avoid duplicate effects. See [Lesson 3-3: State Machines and Checkpoints](../knowledge/week03/3-3.md).

## 6. Claude Agent SDK: what it supplies

Claude Agent SDK is a Python/TypeScript library that runs the Claude Code agent runtime. It supplies the model/tool loop and context machinery, with interfaces for tools, hooks, permissions, skills, and sessions. It is more than a thin HTTP client.

Your application supplies the product interface, domain behavior, business integrations, and deployment. [SDK overview](https://code.claude.com/docs/en/agent-sdk/overview)

### Configuring prompts, skills, and SOPs

```text
/app/my-agent/
├── system-prompt.md
├── CLAUDE.md
└── .claude/skills/analyze-upload/SKILL.md
```

| Material | Configuration |
|---|---|
| Identity and overall behavior | `system_prompt` in Python / `systemPrompt` in TypeScript |
| Shared project instructions | `CLAUDE.md`, loaded through project setting sources |
| Specialized SOP | A skill's `SKILL.md` |
| Mandatory execution rule | Tool permissions, hooks, or application code |

```python
from pathlib import Path
from claude_agent_sdk import ClaudeAgentOptions

agent_dir = Path("/app/my-agent")
options = ClaudeAgentOptions(
    cwd=str(agent_dir),
    system_prompt=(agent_dir / "system-prompt.md").read_text(),
    setting_sources=["project"],
    skills="all",
    allowed_tools=["Read", "Glob", "Grep"],
    max_turns=20,
)
```

The system-prompt file is loaded by our code; its filename has no special SDK meaning. `CLAUDE.md` is project context alongside the system prompt. `cwd` selects the working directory; it does not create a sandbox.

`allowed_tools` pre-approves named tools; it is not a complete deny-all-other-tools boundary. Configure actual tool access and approval handling separately.

Example skill:

```markdown
---
name: analyze-upload
description: Analyze uploaded documents and summarize their findings.
---

1. Locate and read the relevant documents.
2. Extract the main claims and supporting evidence.
3. Identify missing information or inconsistencies.
4. Summarize with source filenames.
```

Sources: [System prompts](https://code.claude.com/docs/en/agent-sdk/modifying-system-prompts), [Skills](https://code.claude.com/docs/en/agent-sdk/skills).

### Conversation history: who appends it?

| Interface | Responsibility for prior context |
|---|---|
| Direct Chat Completions or Claude Messages API | Calling application supplies relevant previous messages |
| Claude Agent SDK | SDK/runtime manages session context on the application's behalf |
| OpenAI Responses with conversation state references | OpenAI can supply prior context through the referenced state |

Claude Agent SDK is not OpenAI's Responses API. The course's “client manages history” principle still applies to a stateless model API: the SDK is part of that client-side software.

Sources: [Claude Messages API](https://platform.claude.com/docs/en/api/messages/create), [OpenAI conversation state](https://developers.openai.com/api/docs/guides/conversation-state).

### Where SDK sessions are stored

By default, transcript files live on the machine running the runtime:

```text
~/.claude/projects/<encoded-working-directory>/<session-id>.jsonl
```

`~` belongs to the OS user running the agent. These are ordinary local files, not `/tmp` files by default. A library can write files; the SDK/runtime supplies the storage logic and your host supplies the disk.

Configure another root with:

```python
options = ClaudeAgentOptions(
    cwd="/app/my-agent",
    env={"CLAUDE_CONFIG_DIR": "/data/claude"},
)
```

Transcripts then live beneath `/data/claude/projects/`. This changes the configuration root, not only transcripts.

For follow-ups, retain the session ID and use `resume`, or maintain an appropriate SDK client session. A fresh `query()` starts a new session by default. The ID is a lookup key, not the history itself. [SDK sessions](https://code.claude.com/docs/en/agent-sdk/sessions)

### External persistence and long-term memory

The SDK supports a `session_store` adapter (`sessionStore` in TypeScript). Its required `append` and `load` methods mirror transcript entries to external storage and retrieve them for resumption. AWS S3, Redis, and Postgres reference adapters are provided as examples to adapt, not hosted storage included with the package. Local transcript files still exist. [External session storage](https://code.claude.com/docs/en/agent-sdk/session-storage)

Separately, your application can provide domain memory tools such as:

```text
search_memory(query) → relevant memories scoped to the authenticated user
save_memory(content, kind) → persist a memory update under application rules
```

Possible designs include structured preferences in a database, notes as Markdown in S3, and embeddings for semantic retrieval. Embeddings index information; retain the original text too. Retrieval can happen before the model call or through an agent-requested tool.

### Scaling to many users

Millions of registered users do not imply millions of permanently running agents. Store inactive histories and allocate execution capacity to active work.

```text
Website/API servers → queue/routing → agent workers
                                         ├── active local session files
                                         ├── durable transcript store
                                         └── application database
```

The backend maps users and conversations to SDK sessions, verifies ownership, and coordinates concurrent writes to one conversation. It must also ensure that an agent can restore both needed history and workspace data after worker replacement.

## 7. AgentCore: platform, Runtime, and Harness

**AgentCore is a platform, not a container.** Its components include Runtime, Harness, Memory, Identity, Gateway, Browser, and Code Interpreter.

| Choice | Agent engine | Hosting |
|---|---|---|
| Claude Agent SDK on your own infrastructure | Claude SDK/runtime | You operate the chosen hosting stack |
| Claude Agent SDK on AgentCore Runtime | Claude SDK/runtime | AWS operates Runtime |
| AgentCore Harness | AWS-managed harness | AWS-managed execution environment |

AgentCore Runtime hosts your application. AgentCore Harness supplies the engine as well. [AWS component overview](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/what-is-bedrock-agentcore.html)

### Runtime isolation

For microVM compute, the first invocation with a new runtime session ID creates a dedicated isolated environment. Calls to the same active session reuse it. The boundary surrounds the whole agent application; it does not automatically create a separate sandbox for each tool call.

```text
Runtime session microVM
├── Your agent application
├── Claude Agent SDK
├── Commands launched locally by the agent
└── Session filesystem
```

Your backend still enforces user-to-session ownership. External S3/database access depends on permissions and application scoping. On-demand isolation does not automatically make shared external data private. AgentCore also offers an Instances compute option; microVM descriptions are not universal to every compute configuration. [Runtime sessions](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-sessions.html)

### Runtime storage

Placing the SDK in Runtime does not automatically upload its transcripts to AgentCore Memory. Configure a persistent filesystem or the SDK's external session store.

For example, if Runtime mounts storage at `/mnt/session`, point `CLAUDE_CONFIG_DIR` to `/mnt/session/claude`. These are two separate settings: one provisions storage, the other directs SDK writes.

At the time of this discussion, managed session storage for microVMs is in preview. It survives stop/resume but expires after 14 idle days and resets on runtime version updates. Other options include EFS and S3 Files mounts; Instances can use capacity-provider volumes. Choose retention deliberately rather than treating session storage as a permanent archive. [Filesystem configuration and lifecycle](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-filesystem-configurations.html)

## 8. Example A: Claude Agent SDK on AgentCore Runtime

### The website backend and agent app are separate

```text
Browser → website backend → AWS InvokeAgentRuntime API
                              → agent app's HTTP server
                                → registered Python handler
                                  → Claude Agent SDK → model/tools
```

The website backend handles authentication, conversation lookup, and response delivery. The agent app configures and invokes the SDK. AgentCore Runtime hosts that agent app; it does not require another server you separately provision for `agent.py`.

### Who calls `async def invoke(payload, context)`?

```python
import os
from bedrock_agentcore.runtime import BedrockAgentCoreApp
from claude_agent_sdk import ClaudeAgentOptions, ResultMessage, query

app = BedrockAgentCoreApp()

@app.entrypoint
async def invoke(payload, context):
    options = ClaudeAgentOptions(
        system_prompt=(
            "You are an AI engineering tutor. Answer directly, "
            "explain the mechanism, and give one concrete example."
        ),
        model=os.environ["BEDROCK_MODEL_ID"],
        env={
            "CLAUDE_CODE_USE_BEDROCK": "1",
            "AWS_REGION": os.environ["AWS_REGION"],
        },
        resume=payload.get("claude_session_id"),
        max_turns=10,
    )
    async for message in query(prompt=payload["prompt"], options=options):
        if isinstance(message, ResultMessage):
            return {
                "answer": message.result,
                "claude_session_id": message.session_id,
                "status": message.subtype,
            }

if __name__ == "__main__":
    app.run()
```

`@app.entrypoint` registers the handler. `app.run()` starts the server. The server calls the handler when AgentCore routes an invocation to it. `invoke` is our chosen function name, not magic syntax. `payload` contains application input; `context` contains runtime request information.

This minimal handler omits application-specific persistence, streaming, and error handling. A follow-up needs the SDK transcript to be available, not just its ID.

Sources: [AWS framework integration](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/using-any-agent-framework.html), [Anthropic Bedrock environment configuration](https://github.com/anthropics/commerce-agents/blob/main/docs/deployment.md).

### Calling it from the website backend

```python
import boto3
import json
import uuid

client = boto3.client("bedrock-agentcore", region_name="us-west-2")
runtime_session_id = str(uuid.uuid4())  # Persist per conversation.

response = client.invoke_agent_runtime(
    agentRuntimeArn="YOUR_DEPLOYED_RUNTIME_ARN",
    runtimeSessionId=runtime_session_id,
    payload=json.dumps({"prompt": "What is an agent sandbox?"}).encode(),
)
result = json.loads(response["response"].read())
```

Save the returned Claude session ID. On follow-ups, reuse the runtime ID and include `claude_session_id` in the payload. Resolve these IDs from the authenticated user's conversation record.

| ID | Meaning |
|---|---|
| Website conversation ID | Chat shown in your product |
| AgentCore runtime session ID | Execution session in AWS |
| Claude SDK session ID | Transcript/conversation resumed by Claude's runtime |

### Deployment through the AWS console

1. Package the agent application and dependencies into an image that starts the server.
2. Push the image to ECR.
3. Open AgentCore → Runtime → Create runtime / Host agent or tool.
4. Choose ECR container as the source and provide a specific image URI.
5. Configure the compatible compute/image architecture, HTTP protocol, execution role, environment variables, networking, and storage.
6. Create the runtime and use its ARN from the backend.

```text
ECR stores the image → AgentCore pulls and executes it
```

The execution role needs the permissions used by the application, including model access. ECR is a registry, not the application's host.

References: [AWS console ECR hosting example](https://aws.amazon.com/blogs/machine-learning/integrating-aws-api-mcp-server-with-amazon-quick-suite-using-amazon-bedrock-agentcore-runtime/), [Claude SDK + AgentCore workshop](https://github.com/aws-samples/sample-agentic-ai-with-claude-agent-sdk-and-amazon-bedrock-agentcore).

## 9. Example B: AgentCore Harness

With Harness, configure AWS's managed engine instead of deploying the preceding `agent.py`. A basic agent needs neither Claude Agent SDK nor a custom image. A custom execution environment remains an option when dependencies require it.

```text
Browser → website backend → InvokeHarness → managed loop → model/tools
```

### Configure through the console

Open AgentCore → Harness. Quick create asks for a name and opens a playground. The full creation flow exposes model, system prompt, tools, skills, memory, limits, inbound authentication, and execution-role settings.

A tutor configuration could use:

```text
Name: CourseTutor
Model: An available Claude model
Instructions: Answer directly, explain the mechanism, give an example.
Tools: Only the integrations needed to access course material.
Memory: Enable and choose the desired strategies.
```

Test in the playground, then use the harness ARN from your backend. Save permanent settings on the harness; invocation overrides only affect that call. [Console walkthrough](https://repost.aws/articles/AR0nrnyysAQtukeC4QA_72nw/getting-started-with-amazon-bedrock-agentcore-harness), [Model and instruction configuration](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/harness-models.html).

### Create and invoke programmatically

Create once with a suitable execution role:

```bash
aws bedrock-agentcore-control create-harness \
  --harness-name CourseTutor \
  --execution-role-arn "YOUR_HARNESS_EXECUTION_ROLE_ARN" \
  --system-prompt '[{"text":"You are an AI engineering tutor. Explain clearly with examples."}]'
```

After the harness is ready, invoke it:

```python
import boto3
import uuid

client = boto3.client("bedrock-agentcore", region_name="us-west-2")
session_id = str(uuid.uuid4())  # Save and reuse for this conversation.

response = client.invoke_harness(
    harnessArn="YOUR_HARNESS_ARN",
    runtimeSessionId=session_id,
    actorId="AUTHENTICATED_USER_ID",
    messages=[{
        "role": "user",
        "content": [{"text": "What is an agent sandbox?"}],
    }],
)

for event in response["stream"]:
    if "contentBlockDelta" in event:
        delta = event["contentBlockDelta"].get("delta", {})
        if "text" in delta:
            print(delta["text"], end="", flush=True)
    elif "runtimeClientError" in event:
        raise RuntimeError(event["runtimeClientError"]["message"])
```

Use a recent compatible AWS SDK. Set the actor ID from authenticated backend state, not an arbitrary user-supplied identity. [Harness quickstart](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/harness-get-started.html)

“Managed” still leaves your website, authentication, conversation ownership, business data, and custom tool implementations with you. The harness does not know your business's approval rules unless you configure and enforce them.

## 10. What Harness managed memory provides

AgentCore Memory supports persisted conversation events and extracted knowledge across sessions. It is a service-managed memory system, separate from workspace files. [AgentCore Memory overview](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/memory.html)

| Type/strategy | Purpose | Tutor example |
|---|---|---|
| Short-term events | Retain the conversation's messages and tool interactions | Understand what “that example” refers to |
| Semantic | Extract facts | User is building an AWS agent website |
| User preference | Retain stated preferences | User prefers Python |
| Summarization | Capture conversation summaries | Previous chat covered sessions and storage |
| Episodic | Record significant experiences | A deployment attempt and how its error was resolved |

With memory enabled, Harness loads history for the session. Active long-term strategies support automatic retrieval into subsequent model context. `actorId` scopes the interacting entity; the session ID identifies the conversation. “Short-term” is a functional label, not a claim that storage exists only in RAM. Configure retention and strategies explicitly; creation defaults differ between the service API and CLI. [Harness memory behavior](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/harness-memory.html)

This can replace a custom conversational-memory pipeline for suitable use cases. It does not automatically preserve uploaded PDFs or generated artifacts, and it is not a replacement for the authoritative course library.

Example outcome: a user states a Python preference in one chat; a later chat can retrieve that preference without replaying the entire earlier transcript. Extraction/retrieval is selective, so do not treat every past statement as guaranteed to be recalled exactly.

## 11. Choosing an approach

| Priority | Starting point |
|---|---|
| Claude's existing agent behavior, hooks, and skills | Claude Agent SDK |
| That SDK with AWS-managed execution | Claude Agent SDK on AgentCore Runtime |
| Configure a managed engine and minimize agent-server code | AgentCore Harness |
| A provider-flexible programmable harness | Evaluate LangChain Deep Agents |
| A managed Codex harness | Evaluate OpenAI Agents API |

Other options discussed: [Deep Agents](https://docs.langchain.com/oss/python/deepagents/overview) and [OpenAI Agents API](https://developers.openai.com/api/docs/guides/agents-api/overview). These are alternatives with different deployment and customization contracts, not interchangeable package names.

The initial direction selected in the discussion was to understand Claude Agent SDK first, then compare it with Runtime hosting and the fully managed Harness option. No AWS deployment was performed.

## 12. Corrections and review questions

### Common misunderstandings resolved

- **“A library cannot store sessions.”** Library/runtime code can write local files.
- **“The backend must manually append history when using Claude Agent SDK.”** The SDK performs that work; the application still handles ownership and durability.
- **“SDK sessions are stored in the model provider's cloud automatically.”** Default SDK transcripts are local to its runtime host.
- **“A session ID contains the conversation.”** It identifies stored state that must remain available.
- **“AgentCore is a container.”** It is a platform; Runtime executes deployed applications.
- **“I need another host for `agent.py` when using AgentCore Runtime.”** Runtime is that host.
- **“Runtime replaces Claude Agent SDK.”** It can host the SDK. Harness is the managed-engine alternative.
- **“Every tool call needs a new sandbox.”** A task/session can reuse an environment; remote service tools may execute elsewhere.
- **“Persistent session files, long-term memory, and artifacts are one thing.”** They have different roles and lifecycles.
- **“Managed Harness means no application responsibilities.”** User identity, business tools, data, and policies still need application design.

### Self-check

1. Trace a browser message to the `@app.entrypoint` handler. Which component makes each call?
2. Where would Claude SDK transcripts be written inside a default container?
3. What does `CLAUDE_CONFIG_DIR` change, and what does it not provision?
4. What must survive to resume a conversation on a replacement worker?
5. Why are runtime session IDs and Claude SDK session IDs different?
6. How does Harness managed memory differ from Runtime session filesystem storage?
7. Which approval rules belong in Markdown, and which need code enforcement?
8. What changes when replacing Claude Agent SDK + Runtime with AgentCore Harness?

## 13. Other workspace work discussed

The conversation also covered adapting repository guidance from `CLAUDE.md` into `AGENTS.md` and converting remaining course PDFs into English Markdown. The recorded work included lessons 3-3, 3-4, and 3-5 and an updated knowledge index. This note consolidates the architectural learning from the subsequent questions; it does not rerun those earlier tasks.

See [AGENTS.md](../AGENTS.md), [Knowledge index](../knowledge/INDEX.md), and the lesson links above for continued review.

## 14. Follow-up: where Harness instructions, skills, actions, and memory live

Added: 2026-10-04.

### Instructions and skills are configuration inputs to the managed harness

The system prompt, `agent.md`, and skills describe agent behavior. They are not the entire harness implementation: AWS supplies the managed loop and supporting machinery.

| Material | Where/how to provide it |
|---|---|
| System prompt | The Harness resource's `systemPrompt` configuration, set through the console or API |
| General instructions maintained in `agent.md` | Keep the source file in Git or S3; have your deployment code read its text and supply it as instructions |
| Skills and task-specific SOPs | Register skill sources from S3, Git, an existing filesystem path, or AWS's skill catalog |
| Tool definitions | Harness tool configuration or connected Gateway/MCP tool schemas |
| Tool implementations | Lambda, an API service, an MCP server, your backend, or the managed execution tools |
| Managed conversation events and extracted memories | AgentCore Memory |
| Uploaded documents and output artifacts | Separate file/object storage, such as S3 |

Do not assume uploading an arbitrary `agent.md` to S3 makes the Harness discover or apply it. Explicitly connect the content through the relevant configuration. You can version your source instructions in Git even though the deployed prompt is stored in the Harness resource. [Prompt configuration](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/harness-models.html)

Example S3 skill layout:

```text
s3://my-agent-assets/skills/analyze-document/
├── SKILL.md
├── references/
│   └── reporting-guidelines.md
└── scripts/
    └── extract_tables.py
```

Register the skill directory:

```python
skills = [
    {"s3": {"uri": "s3://my-agent-assets/skills/analyze-document/"}}
]
```

The Harness execution role needs access to that source. Skill content is fetched into the session environment, while full instructions are loaded into model context when needed. S3 is optional; Git and the other supported sources are alternatives. [Skills and progressive loading](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/harness-skills.html)

### Actions do not have to be Lambda functions

A tool has a model-facing interface and an executable implementation. Its interface describes its name, purpose, and arguments. The implementation performs the actual operation.

One useful AWS pattern is:

```text
Harness → AgentCore Gateway → Lambda → database or business API
```

For example, implement `get_order_status` in Lambda, register the Lambda ARN and tool schema as a Gateway target, and connect the Gateway to the Harness. [Gateway Lambda targets](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/gateway-add-target-lambda.html)

Other tool execution options:

| Integration | Execution location |
|---|---|
| Remote MCP tool | The MCP server |
| API exposed through Gateway | The connected service |
| Inline function | Your calling application/backend |
| Built-in shell/file tools | The Harness execution environment |
| Browser or Code Interpreter | The corresponding managed service |

An inline function is not Python source uploaded into the Harness. You provide its schema, receive a tool call, execute your code, and return the result. [Harness tools](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/harness-tools.html)

### Managed memory selects information, not your storage architecture

With configured long-term strategies, AgentCore Memory extracts information such as facts, preferences, summaries, and significant experiences. The selection follows those strategies; it is not a guarantee that every important statement will be remembered.

The extracted records remain within the managed AgentCore Memory service. The service does not automatically decide to put one preference into your PostgreSQL database, another fact into your vector database, and a summary into your S3 bucket. If you want that routing, implement it in your own memory service.

Harness integrates managed memory storage and retrieval, so you do not need a Lambda merely to save or retrieve managed memories. Your application still configures strategies/retention and supplies the authenticated actor and conversation identifiers. [Harness memory integration](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/harness-memory.html)

### What is a custom memory tool?

A custom tool is a function or service you implement and expose to the agent. For example:

```text
Name: search_company_memory
Description: Find relevant prior project decisions for the current user.
Input: query (string)
Output: relevant passages and source references
```

An illustrative implementation flow:

```text
Agent calls search_company_memory("previous deployment decisions")
  → Tool obtains authenticated user/tenant context
  → Searches that user's vector index
  → Fetches matching source text from S3 if needed
  → Returns relevant passages and references
  → Harness feeds the result to the model
```

This can be implemented as Lambda through Gateway, a remote MCP tool, or an inline function executed by your backend. The model needs the tool interface; your code knows the storage details. A separate `save_memory` tool or application workflow handles writes if needed. User identity and storage access must come from trusted application context, not an unchecked model argument.

Both memory approaches can coexist: managed memory remembers conversational preferences, while custom retrieval searches an authoritative company document collection. The document collection remains its own source of truth.

## 15. Follow-up: who implements the agent loop?

**In both approaches below, the website backend does not implement the model → tool → result → model loop.**

| Setup | Loop owner | Hosting owner |
|---|---|---|
| AgentCore Harness | AWS's managed Harness | AWS |
| AgentCore Runtime + Claude Agent SDK | Claude Agent SDK inside your agent app | AgentCore Runtime |

Runtime alone supplies hosting, not the agent loop. In the second setup, the SDK supplies the loop. Here, “Claude SDK” means **Claude Agent SDK**, not simply the lower-level Anthropic API client.

The website backend normally coordinates:

```text
Authenticate → locate conversation/session → send message → consume results
```

In the earlier example, this Python code consumes events from an already-running SDK loop:

```python
async for message in query(prompt=user_message, options=options):
    # Handle SDK events/results for the application.
    ...
```

The `async for` is not a hand-written reasoning loop. The SDK performs the repeated model calls and tool interactions internally. [Claude Agent SDK overview](https://code.claude.com/docs/en/agent-sdk/overview)

### Exception requiring client participation: inline functions

For Harness-executed tools such as configured MCP/Gateway tools, the managed Harness handles the tool round trip. For inline functions, it returns a tool call to your application:

```text
Backend invokes Harness
  → Harness reasons and requests an inline function
  → Backend executes the function or obtains required approval
  → Backend submits the matching tool call and result
  → Harness resumes reasoning
```

Your backend implements this tool-dispatch/result-return path, while AWS still owns the managed reasoning loop. The documented inline protocol requires sending both the assistant tool-use message and the correlated tool-result message when resuming. [Inline tool protocol](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/harness-tools.html#inline-function-calls)

### Additional review questions

1. Why does placing `agent.md` in S3 not automatically configure a Harness?
2. How do a skill's instructions differ from a tool's executable implementation?
3. What is the role of Gateway between Harness and a Lambda tool?
4. Does managed memory decide which of your databases should store each memory?
5. How could managed user preferences coexist with custom S3/vector retrieval?
6. Which component owns the loop when Claude Agent SDK is hosted on Runtime?
7. When must the backend participate in a Harness tool round trip?
