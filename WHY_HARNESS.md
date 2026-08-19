# Why DeepSeek Harness?

BridgeLLM supports two execution modes:

- **Direct inference** for simple model calls.
- **Harness execution** for agentic workloads that require tools, sessions, repeated actions, or runtime extensibility.

DeepSeek Harness is used as the agent runtime behind the second mode.

The important distinction is:

**A vanilla LLM API performs model inference.  
An agent harness manages the execution environment around the model.**

## Vanilla LLM inference

A normal OpenAI-compatible request is essentially:

```text
+-------------+
| Application |
+-------------+
       |
       |
+-------------+
| LLM API     |
+-------------+
       |
       |
+-------------+
| Model       |
+-------------+
```

The application sends messages and receives a model response.

This is ideal when the task only needs:

- text generation;
- reasoning over supplied context;
- structured output;
- classification;
- extraction;
- simple question answering.

Anything beyond the model call must normally be implemented by the application.

Examples include:

- tool execution;
- repeated model/tool loops;
- session management;
- workspace access;
- MCP integration;
- tool result logging;
- persistence;
- agent state;
- runtime permissions.

BridgeLLM exposes this simpler path through:

`POST /v1/direct`

## Agent harness execution

An agent runtime adds an execution layer around the model.

```text
+-------------+
| Application |
+-------------+
       |
       |
+-------------+
| BridgeLLM   |
+-------------+
       |
       |
+-------------+
| Harness     |
+-------------+
       |
       +-------------------+
       |                   |
+-------------+     +-------------+
| Model       |     | Tools       |
+-------------+     +-------------+
       |                   |
       +-------------------+
               |
               |
        +-------------+
        | Agent Loop  |
        +-------------+
```

The model can act, observe the result, and continue.

A typical sequence becomes:

```text
+----------------+
| User request   |
+----------------+
        |
        |
+----------------+
| Model decides  |
| next action    |
+----------------+
        |
        |
+----------------+
| Tool executes  |
+----------------+
        |
        |
+----------------+
| Result returns |
| to model       |
+----------------+
        |
        |
+----------------+
| Model continues|
+----------------+
        |
        |
+----------------+
| Final answer   |
+----------------+
```

BridgeLLM exposes this mode through:

`POST /v1/harness`

## What Harness adds

The main value of DeepSeek Harness is not a different model.

The same underlying model can be used in both direct and Harness modes.

Harness adds the runtime capabilities around the model.

| Capability | Vanilla API | Harness |
|---|---|---|
| Model inference | Yes | Yes |
| Multi-step agent loop | Application responsibility | Built into runtime |
| Tool registry | Application responsibility | Runtime capability |
| Shell and filesystem tools | Application integration | Available through plugins |
| MCP integration | Application integration | MCP client plugin |
| Sessions | Application responsibility | Runtime session system |
| Tool-call events | Application responsibility | Runtime event pipeline |
| Runtime-created tools | Usually custom work | Cordis |
| Runtime composition | Application architecture | Plugin composition |

## Why tool-enabled execution matters

A model cannot access information that is not present in its prompt unless some external mechanism provides it.

For example, a direct model request cannot automatically inspect a local project file.

```text
+-------------+
| Question    |
+-------------+
       |
       |
+-------------+
| Model       |
+-------------+
```

The model can reason only over the supplied input.

With an agent runtime:

```text
+-------------+
| Question    |
+-------------+
       |
       |
+-------------+
| Agent       |
+-------------+
       |
       +----------------+
       |                |
+-------------+   +-------------+
| Read file   |   | Run command |
+-------------+   +-------------+
       |                |
       +----------------+
               |
               |
        +-------------+
        | Observation |
        +-------------+
               |
               |
        +-------------+
        | Model       |
        +-------------+
               |
               |
        +-------------+
        | Answer      |
        +-------------+
```

The model becomes part of an execution loop instead of being only a text generator.

## Why DeepSeek Harness specifically?

DeepSeek Harness is useful because it is highly composable.

The runtime is built around plugins rather than a large fixed core.

Conceptually:

```text
+==================================================+
|                 Harness Runtime                  |
+==================================================+
|                                                  |
|  +------------------+                            |
|  | Model adapter    |                            |
|  +------------------+                            |
|                                                  |
|  +------------------+                            |
|  | Agent loop       |                            |
|  +------------------+                            |
|                                                  |
|  +------------------+                            |
|  | Tool registry    |                            |
|  +------------------+                            |
|                                                  |
|  +------------------+                            |
|  | Filesystem       |                            |
|  +------------------+                            |
|                                                  |
|  +------------------+                            |
|  | Sandbox          |                            |
|  +------------------+                            |
|                                                  |
|  +------------------+                            |
|  | MCP              |                            |
|  +------------------+                            |
|                                                  |
|  +------------------+                            |
|  | Sessions         |                            |
|  +------------------+                            |
|                                                  |
|  +------------------+                            |
|  | Cordis plugins   |                            |
|  +------------------+                            |
|                                                  |
+==================================================+
```

This makes it possible to replace or extend parts of the runtime without rebuilding BridgeLLM itself around a custom agent framework.

## The role of Cordis

Cordis is one of the main reasons Harness is interesting for BridgeLLM.

It allows runtime functionality to be defined and activated dynamically.

A simplified lifecycle is:

```text
+----------------+
| Inspect        |
+----------------+
        |
        |
+----------------+
| Define         |
+----------------+
        |
        |
+----------------+
| Package        |
+----------------+
        |
        |
+----------------+
| Run            |
+----------------+
        |
        |
+----------------+
| Tool appears   |
+----------------+
        |
        |
+----------------+
| Invoke         |
+----------------+
```

This creates a third tool layer beyond built-in tools and external MCP tools.

BridgeLLM therefore supports:

```text
+==================================================+
|                   Tool Layers                    |
+==================================================+
|                                                  |
|  +--------------------------------------------+  |
|  | Type 1                                     |  |
|  | Harness built-in tools                     |  |
|  +--------------------------------------------+  |
|                                                  |
|  +--------------------------------------------+  |
|  | Type 2                                     |  |
|  | Stable project tools through MCP           |  |
|  +--------------------------------------------+  |
|                                                  |
|  +--------------------------------------------+  |
|  | Type 3                                     |  |
|  | Runtime-created tools through Cordis       |  |
|  +--------------------------------------------+  |
|                                                  |
+==================================================+
```

## MCP and Harness are different layers

MCP and Harness solve different problems.

MCP answers:

**How can an external program expose tools through a standard protocol?**

Harness answers:

**How does an agent run, choose tools, observe results, maintain sessions, and continue execution?**

A typical BridgeLLM MCP flow is:

```text
+-------------+
| Agent       |
+-------------+
       |
       |
+-------------+
| MCP Client  |
+-------------+
       |
       |
+-------------+
| MCP Server  |
+-------------+
       |
       |
+-------------+
| Tool        |
+-------------+
```

MCP provides the tool boundary.

Harness provides the agent runtime that consumes those tools.

## Why not implement the agent runtime directly in BridgeLLM?

Without Harness, BridgeLLM would need to implement and maintain:

- model/tool loops;
- tool schemas;
- execution state;
- session history;
- tool result events;
- subprocess handling;
- filesystem integration;
- MCP lifecycle;
- dynamic tool registration;
- runtime permissions;
- persistence behavior.

That would make BridgeLLM much larger and more tightly coupled to one agent implementation.

Using Harness keeps the responsibilities separated.

```text
+==================================================+
|                   BridgeLLM                      |
+==================================================+
|                                                  |
|  Stable HTTP API                                 |
|  Model configuration                             |
|  Direct inference                               |
|  Harness integration                            |
|  Structured tool-control endpoints              |
|                                                  |
+==================================================+
                       |
                       |
+==================================================+
|               DeepSeek Harness                   |
+==================================================+
|                                                  |
|  Agent loop                                      |
|  Tool execution                                  |
|  Sessions                                        |
|  MCP                                             |
|  Cordis                                          |
|  Runtime plugins                                 |
|                                                  |
+==================================================+
                       |
                       |
+==================================================+
|                     Model                        |
+==================================================+
```

## Comparison with other agent frameworks

DeepSeek Harness belongs to the same broad category as other agent orchestration systems.

Examples include:

- LangChain;
- LangGraph;
- OpenAI Agents SDK;
- custom tool-calling loops;
- other agent runtimes.

The architectural question is less about one brand versus another and more about where the agent-runtime responsibility should live.

```text
+-----------------------------+
| Build agent runtime locally |
+-----------------------------+
              |
              |
+-----------------------------+
| BridgeLLM owns loops        |
| tools                       |
| sessions                    |
| MCP                         |
| persistence                 |
+-----------------------------+


+-----------------------------+
| Use dedicated runtime       |
+-----------------------------+
              |
              |
+-----------------------------+
| BridgeLLM stays small       |
| Harness owns agent runtime  |
+-----------------------------+
```

BridgeLLM follows the second approach.

## When to use each BridgeLLM mode

Use direct inference when the task only requires the model.

```text
+----------------------+
| Plain model task     |
+----------------------+
           |
           |
+----------------------+
| /v1/direct           |
+----------------------+
```

Use Harness when the task requires an agent.

```text
+----------------------+
| Tools or sessions    |
+----------------------+
           |
           |
+----------------------+
| /v1/harness          |
+----------------------+
```

Use MCP for stable project tools.

```text
+----------------------+
| Stable external tool |
+----------------------+
           |
           |
+----------------------+
| MCP                  |
+----------------------+
```

Use Cordis for runtime-created tools.

```text
+----------------------+
| Dynamic runtime tool |
+----------------------+
           |
           |
+----------------------+
| Cordis               |
+----------------------+
```

## Architectural reason for BridgeLLM

BridgeLLM separates three concerns:

```text
+----------------------+
| Application API      |
+----------------------+
           |
           |
+----------------------+
| Agent Runtime        |
+----------------------+
           |
           |
+----------------------+
| Model Provider       |
+----------------------+
```

The application does not need to know whether a request is handled by a direct model call, a tool-enabled agent loop, an MCP tool, or a runtime-created Cordis plugin.

This separation is the core architectural purpose of BridgeLLM:

**provide a stable application-facing API while keeping both the model provider and the agent runtime replaceable.**
