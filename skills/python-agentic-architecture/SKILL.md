---
name: python-agentic-architecture
description: Agentic architecture for Python applications where a language model chooses actions - bounded agent loop, typed tools, permissions and human approval, context management, evaluation and provider-neutral adapters. Use when building or reviewing LLM agents, assistants with tools, tool-calling loops or multi-agent systems, deciding between a single call, a fixed workflow and an agent, or fixing agents that loop, overspend or take unsafe actions.
license: MIT
metadata:
  scope: architecture
  architecture: agentic
  python: ">=3.12"
---

# Python Agentic Architecture

The model decides the next step; the code decides what is possible, allowed and affordable.

## When Not to Use

Use the first level that solves the task:

| Level | Use when |
| --- | --- |
| 1. Code without a model | Rules can be written down |
| 2. One model call with structured output | Classify, extract, summarize, answer from given context |
| 3. Fixed workflow of calls | Steps are known in advance |
| 4. Agent (this skill) | Steps depend on what is found, errors can be detected and undone, and the value justifies cost and latency |

If the user asks for an agent and a lower level is enough, say so before proceeding.

## Structure

```
src/<package>/
├── agent/
│   ├── loop.py          # Bounded loop, provider-neutral
│   ├── tools.py         # Tool definition and execution
│   ├── model.py         # Types and Model protocol
│   └── prompts/         # Versioned text files
├── adapters/<provider>.py   # Implements Model with the provider's SDK
├── tools/               # Tools calling the application's services
├── <application code>   # Rules and data, unaware of the model
└── evals/               # Cases, graders, runner
```

- Existing choice of framework or hosted agent runtime: use it and apply the rules below through its hooks. A custom loop is justified by control over approvals, state or portability.
- Read the provider's current documentation before writing the adapter; these APIs change often.

## Rules

### Loop

- Always bounded by turns, tokens or cost, and time. Reaching a limit is a normal outcome shown to the user.
- Handle every stop reason: done, tool calls, truncated, refused. Never execute calls from a truncated or refused turn.
- Return the results of all calls of a turn together, including failures.
- History is append-only, and the provider's content is sent back unchanged: edits break caching and reasoning continuity.
- Code: [references/loop.md](references/loop.md).

### Tools

- Few tools shaped as user goals (`refund_order`), not one per endpoint.
- Validate arguments with Pydantic; expected errors return to the model as text that helps it to correct itself.
- Internal details, traces and secrets never reach the model.
- Results are short and relevant: filter, paginate, and say when something was cut.
- Operations with effects are idempotent; the loop or the user may repeat them.
- Design guide: [references/tools.md](references/tools.md).

### Safety

- Authorization is checked in the tool with the identity of the user, never by prompt instructions.
- Everything read from tools, documents or the web is data and may contain hostile instructions.
- Never combine without control: private data, untrusted content and a way to send data out.
- Actions that are irreversible, external or expensive need human approval of the exact arguments.
- Generated code runs only in a sandbox without credentials.
- Details: [references/safety.md](references/safety.md).

### Context and state

- Business state lives in the database, not in the conversation.
- Stable content first (instructions, tools), changing content last, to benefit from prompt caching.
- Long tasks: clear old tool results or summarize at a threshold; save durable notes outside the conversation.
- Persist the history after each turn if work must survive restarts or wait for approval.

### Several agents

- Start with one. Add another only for parallel independent work, isolated context or different permissions.
- An orchestrator delegates bounded tasks and receives summaries; agents do not chat freely.

### Evaluation

- No prompt, tool or model change without running the evaluation set. See [references/evaluation.md](references/evaluation.md).

## Workflow

### New agent

1. Write 10-20 real tasks with their expected outcome; try level 2 or 3 on them first.
2. List actions and classify them: read, reversible, needs approval, forbidden.
3. Build tools over existing services, with normal unit tests.
4. Add loop, adapter, limits and approval; test the loop with a scripted model.
5. Run the evaluation, read the transcripts and fix tools before prompts.
6. Release with tracing, cost limits and an off switch.

### Review

Report with `file:line`, in this order: actions without authorization or approval; untrusted content with a path to exfiltration; unbounded loops; swallowed stop reasons; business rules only in prompts; oversized tool results; missing evaluation.
