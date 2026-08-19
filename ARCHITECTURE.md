# BridgeLLM Architecture

BridgeLLM is a small API layer that gives applications one stable interface for direct LLM inference and agentic execution through DeepSeek Harness.

Its goal is simple:

- keep application code independent from the underlying model runtime;
- support direct and tool-enabled execution;
- expose project tools through MCP;
- expose runtime-created tools through Cordis;
- keep the complete setup reproducible.

## System overview

```text
+-------------------------------------------------------------+
|                         Application                         |
+-------------------------------------------------------------+
                              |
                              |
+=============================================================+
|                         BridgeLLM                           |
|                                                             |
|  +-----------------------+   +---------------------------+  |
|  |      Direct API       |   |        Harness API        |  |
|  |      /v1/direct       |   |       /v1/harness         |  |
|  +-----------------------+   +---------------------------+  |
|                                      |                      |
|                          +-----------+-----------+          |
|                          |                       |          |
|                          |   DeepSeek Harness    |          |
|                          |                       |          |
|                          +-----------+-----------+          |
|                                      |                      |
|              +-----------------------+-------------------+  |
|              |                       |                   |  |
|  +-----------+----------+ +----------+---------+ +-------+--------+ |
|  | Type 1               | | Type 2             | | Type 3         | |
|  | Harness built-ins    | | MCP project tools  | | Cordis tools   | |
|  +----------------------+ +--------------------+ +----------------+ |
+=============================================================+
                              |
                              |
+-------------------------------------------------------------+
|                 OpenAI-compatible LLM API                   |
+-------------------------------------------------------------+
```

## Two execution paths

BridgeLLM has two main inference paths.

### Direct

`POST /v1/direct`

The request goes directly to the configured OpenAI-compatible model endpoint.

```text
+-------------+
| Application |
+-------------+
       |
       |
+-------------+
| BridgeLLM   |
| Direct      |
+-------------+
       |
       |
+-------------+
| LLM API     |
+-------------+
```

Use this path when tools, persistent Harness sessions, and agentic execution are not needed.

### Harness

`POST /v1/harness`

The request is executed through DeepSeek Harness.

```text
+-------------+
| Application |
+-------------+
       |
       |
+-------------+
| BridgeLLM   |
| Harness     |
+-------------+
       |
       |
+-------------+
| DeepSeek    |
| Harness     |
+-------------+
       |
       |
+-------------+
| LLM API     |
+-------------+
```

Harness adds the agent loop, tools, session state, MCP integration, and Cordis dynamic tooling.

## Tool architecture

BridgeLLM supports three tool layers.

```text
+=============================================================+
|                        Harness Tools                        |
+=============================================================+
|                                                             |
|  +-------------------+                                      |
|  | Type 1            |                                      |
|  | Built-in tools    |                                      |
|  | bash              |                                      |
|  | editor            |                                      |
|  +-------------------+                                      |
|                                                             |
|  +-------------------+                                      |
|  | Type 2            |                                      |
|  | MCP tools         |                                      |
|  | project-defined   |                                      |
|  +-------------------+                                      |
|                                                             |
|  +-------------------+                                      |
|  | Type 3            |                                      |
|  | Cordis tools      |                                      |
|  | runtime-defined   |                                      |
|  +-------------------+                                      |
|                                                             |
+=============================================================+
```

### Type 1: Harness built-ins

These are tools supplied by the Harness runtime.

Current BridgeLLM composition includes:

- `bash`
- `str_replace_editor`

They require no BridgeLLM-specific tool server.

### Type 2: MCP project tools

Project-specific tools are exposed through MCP.

The demo server is:

`tools/demo_mcp.py`

The tested tool is:

`mcp__demo__get_order_status`

```text
+----------------+
| Harness Agent  |
+----------------+
        |
        |
+----------------+
| MCP Client     |
+----------------+
        |
        |
+----------------+
| demo_mcp.py    |
+----------------+
        |
        |
+----------------+
| Project Tool   |
+----------------+
```

MCP is the preferred layer for stable application or project tools.

### Type 3: Cordis dynamic tools

Cordis allows the running Harness agent to define and activate tools dynamically.

BridgeLLM exposes this through structured REST endpoints instead of requiring callers to manually write Cordis control prompts.

```text
+-------------------+
| Application       |
+-------------------+
         |
         |
+-------------------+
| /v1/tools/define  |
+-------------------+
         |
         |
+-------------------+
| cordis_define     |
+-------------------+
         |
         |
+-------------------+
| Dynamic Package   |
+-------------------+
         |
         |
+-------------------+
| /v1/tools/run     |
+-------------------+
         |
         |
+-------------------+
| cordis_run        |
+-------------------+
         |
         |
+-------------------+
| Model Tool        |
+-------------------+
```

The verified example dynamically creates:

`double_number`

and then successfully executes:

`double_number(21)`

with result `42`.

## Type 3 lifecycle

A Cordis tool has a lifecycle.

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
| Registered     |
+----------------+
        |
        |
+----------------+
| Invoke         |
+----------------+
        |
        |
+----------------+
| Stop           |
+----------------+
        |
        |
+----------------+
| Undefine       |
+----------------+
```

BridgeLLM currently exposes:

- `GET /v1/tools`
- `POST /v1/tools/define`
- `POST /v1/tools/run`
- `POST /v1/tools/stop`
- `POST /v1/tools/undefine`

Dynamic tools belong to their Harness session/runtime context. They are not currently recreated automatically after a BridgeLLM restart.

For durable project tools, use MCP.

## Sessions

Harness requests may contain a `session_id`.

```text
+----------------+
| First request  |
+----------------+
        |
        |
+----------------+
| Harness        |
| creates ID     |
+----------------+
        |
        |
+----------------+
| session ID     |
+----------------+
        |
        |
+----------------+
| Later request  |
+----------------+
        |
        |
+----------------+
| Same context   |
+----------------+
```

A Type 3 definition and its later `run` and invocation calls must remain in the same active Harness session.

## Reasoning

BridgeLLM treats reasoning as a provider/model capability rather than enforcing one universal list.

A request may include:

```json
{
  "reasoning": "low"
}
```

or omit the field and let the provider use its default.

For the currently tested model, the verified reasoning values are:

- `low`
- `medium`
- `xhigh`

A Harness session keeps the reasoning mode it started with. BridgeLLM prevents changing that mode in the middle of an existing session.

## Runtime composition

The Harness runtime loads the Cordis composition from:

`harness/config.cordis.yml`

The composition currently contains the core runtime services, built-in tools, MCP client, Cordis host runner, Cordis tools, and session persistence.

```text
+------------------------+
| config.cordis.yml      |
+------------------------+
            |
            |
+------------------------+
| LLM provider           |
+------------------------+
            |
            |
+------------------------+
| Sandbox and filesystem |
+------------------------+
            |
            |
+------------------------+
| Agent spine            |
+------------------------+
            |
            |
+------------------------+
| Built-in tools         |
+------------------------+
            |
            |
+------------------------+
| MCP client             |
+------------------------+
            |
            |
+------------------------+
| Cordis host and tools  |
+------------------------+
            |
            |
+------------------------+
| Session persistence    |
+------------------------+
```

## Reproducible setup

BridgeLLM does not depend on a manually prepared global Harness installation.

`setup.sh` reconstructs the tested environment using pinned versions.

```text
+-------------------+
| versions.env      |
+-------------------+
         |
         |
+-------------------+
| setup.sh          |
+-------------------+
         |
         |
+-------------------+
| Local Node        |
+-------------------+
         |
         |
+-------------------+
| Local pnpm        |
+-------------------+
         |
         |
+-------------------+
| Pinned Harness    |
| source commit     |
+-------------------+
         |
         |
+-------------------+
| Build runtime     |
+-------------------+
         |
         |
+-------------------+
| .runtime          |
+-------------------+
```

Important reproducibility files:

- `versions.env`
- `requirements.lock`
- `setup.sh`

Generated local directories are not committed:

- `.venv/`
- `.runtime/`
- `.toolchain/`
- `.vendor/`
- `.sessions/`

## Runtime files

```text
bridgellm
|
+-- app
|   +-- config.py
|   +-- cordis.py
|   +-- direct.py
|   +-- harness.py
|   +-- main.py
|
+-- harness
|   +-- config.cordis.yml
|
+-- tools
|   +-- demo_mcp.py
|
+-- workspace
|
+-- requirements.lock
+-- requirements.txt
+-- versions.env
+-- setup.sh
+-- run.sh
+-- README.md
+-- ARCHITECTURE.md
```

## API surface

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/health` | Service health |
| `POST` | `/v1/direct` | Direct model inference |
| `POST` | `/v1/harness` | Harness inference and tool use |
| `GET` | `/v1/tools` | Inspect dynamic Cordis plugins |
| `POST` | `/v1/tools/define` | Define a Cordis package |
| `POST` | `/v1/tools/run` | Activate or update a package |
| `POST` | `/v1/tools/stop` | Stop a dynamic plugin |
| `POST` | `/v1/tools/undefine` | Remove a dynamic plugin |

## Process model

BridgeLLM creates Harness runtimes lazily by reasoning mode.

```text
+--------------------+
| BridgeLLM process  |
+--------------------+
          |
          |
+====================+
| HarnessRunner      |
+====================+
|                    |
| +----------------+ |
| | auto runtime   | |
| +----------------+ |
|                    |
| +----------------+ |
| | low runtime    | |
| +----------------+ |
|                    |
| +----------------+ |
| | medium runtime | |
| +----------------+ |
|                    |
| +----------------+ |
| | xhigh runtime  | |
| +----------------+ |
|                    |
+====================+
```

This prevents reasoning configuration from leaking between sessions that use different reasoning modes.

## Design rule

Use the simplest execution layer that solves the task.

```text
+-----------------------+
| Need plain inference  |
+-----------------------+
            |
            |
+-----------------------+
| Direct                |
+-----------------------+


+-----------------------+
| Need agent or tools   |
+-----------------------+
            |
            |
+-----------------------+
| Harness               |
+-----------------------+


+-----------------------+
| Stable project tool   |
+-----------------------+
            |
            |
+-----------------------+
| MCP                   |
+-----------------------+


+-----------------------+
| Runtime-created tool  |
+-----------------------+
            |
            |
+-----------------------+
| Cordis                |
+-----------------------+
```

That separation is the main architectural idea behind BridgeLLM.
