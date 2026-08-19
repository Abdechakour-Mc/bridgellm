<p align="center">
  <img src="assets/bridgellm.svg" alt="BridgeLLM" width="112" />
</p>

# BridgeLLM

A small reusable API layer for running an OpenAI-compatible LLM either directly or through DeepSeek Harness.

BridgeLLM keeps provider access simple while exposing three levels of tooling:

- **Type 1 — Harness built-ins:** shell/editor tools provided by Harness.
- **Type 2 — MCP tools:** project-specific tools exposed through Model Context Protocol.
- **Type 3 — Cordis tools:** tools created and activated dynamically at runtime.

## Architecture

```text
Application
    |
    v
BridgeLLM
    |
    +-- /v1/direct ---------> OpenAI-compatible LLM
    |
    +-- /v1/harness --------> DeepSeek Harness
                                |
                                +-- Type 1: built-ins
                                +-- Type 2: MCP
                                +-- Type 3: Cordis
```

## Setup

### Requirements

Current reproducible setup targets **Linux x86_64**.

You need:

- the pinned Python version listed in `versions.env`
- `git`, `curl`, `tar`, and `sha256sum`
- an OpenAI-compatible LLM endpoint

Node, pnpm, DeepSeek Harness source, the Harness runtime, and Python dependencies are installed/built from pinned versions by `setup.sh`.

### Install

```bash
git clone https://github.com/Abdechakour-Mc/bridgellm.git bridgellm
cd bridgellm
bash setup.sh
```

On first setup, `.env` is created from `.env.example`.

Configure your model endpoint if necessary:

```env
LLM_PROVIDER=custom
LLM_BASE_URL=http://127.0.0.1:8000/v1
LLM_API_KEY=local
LLM_MODEL=qwen38
LLM_MAX_TOKENS=4096
```

Start BridgeLLM:

```bash
./run.sh
```

Default address:

```text
http://127.0.0.1:8080
```

Health check:

```bash
curl http://127.0.0.1:8080/health
```

## API

### Direct LLM call

```bash
curl http://127.0.0.1:8080/v1/direct \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Answer only with 42.",
    "reasoning": "low"
  }'
```

### Harness call

```bash
curl http://127.0.0.1:8080/v1/harness \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Answer only with 42.",
    "reasoning": "low"
  }'
```

Harness responses include a `session_id`. Reuse it to continue the same session.

### MCP tool

The included demo MCP server provides `get_order_status`:

```bash
curl http://127.0.0.1:8080/v1/harness \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Call mcp__demo__get_order_status with order_id A100. Return only the status.",
    "reasoning": "low"
  }'
```

### Dynamic Cordis tools

BridgeLLM exposes structured endpoints for Type 3 tooling:

```text
GET  /v1/tools
POST /v1/tools/define
POST /v1/tools/run
POST /v1/tools/stop
POST /v1/tools/undefine
```

A dynamic tool is created with `/v1/tools/define`, activated with `/v1/tools/run`, and then becomes available to Harness in that session.

## Reasoning

`reasoning` is optional. When omitted, BridgeLLM lets the configured provider/model use its default.

When a Harness session is created with an explicit reasoning level, that session keeps the same level for its lifetime.

## Reproducibility

BridgeLLM pins the environment that was tested end-to-end:

- `versions.env` — Python, Node, pnpm, Harness repository and exact Harness commit
- `requirements.lock` — exact Python package versions
- Harness dependencies — installed with its committed pnpm lockfile
- `.runtime/` — generated locally from the pinned Harness source

Generated dependencies and runtime artifacts are intentionally not committed; `setup.sh` reconstructs them.

## Project layout

```text
bridgellm/
├── app/                 # BridgeLLM API and runners
├── harness/             # Harness/Cordis configuration
├── tools/               # MCP tools
├── workspace/           # Harness workspace
├── setup.sh             # Reproducible bootstrap
├── run.sh               # Start the API
├── versions.env         # Toolchain + Harness pins
├── requirements.lock    # Python lockfile
└── .env.example         # Runtime configuration example
```

## Current status

**v1 core is complete and working:** direct calls, Harness sessions, reasoning passthrough, Type 1 tools, MCP Type 2 tools, Cordis Type 3 tools, and reproducible local setup.

Dynamic Cordis tools are runtime/session scoped. Durable recreation across service restarts can be added later if needed.
