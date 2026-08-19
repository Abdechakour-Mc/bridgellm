<p align="center">
  <img src="assets/bridgellm.svg" alt="BridgeLLM" width="112" />
</p>

# BridgeLLM

A small, reproducible API layer for running an OpenAI-compatible LLM either directly or through DeepSeek Harness.

BridgeLLM provides one interface for:

- **Direct inference** — simple model calls without an agent loop.
- **Harness execution** — sessions, reasoning, and tool use.
- **Type 1 tools** — built-in Harness tools.
- **Type 2 tools** — project tools exposed through MCP.
- **Type 3 tools** — dynamic tools created at runtime through Cordis.

For the full system design, request paths, tool architecture, session model, Cordis lifecycle, and reproducible runtime layout, see **[ARCHITECTURE.md](ARCHITECTURE.md)**.

## Quick start

### Requirements

The current reproducible setup targets **Linux x86_64**.

You need:

- the pinned Python version listed in `versions.env`;
- `git`, `curl`, `tar`, and `sha256sum`;
- an OpenAI-compatible LLM endpoint.

Node, pnpm, DeepSeek Harness source, the Harness runtime, and Python dependencies are installed or built automatically by `setup.sh`.

### Install

```bash
git clone https://github.com/Abdechakour-Mc/bridgellm.git
cd bridgellm
bash setup.sh
```

On first setup, `.env` is created from `.env.example`.

Configure your model endpoint if needed:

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

### Direct inference

```bash
curl http://127.0.0.1:8080/v1/direct \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Answer only with 42.",
    "reasoning": "low"
  }'
```

### Harness

```bash
curl http://127.0.0.1:8080/v1/harness \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Answer only with 42.",
    "reasoning": "low"
  }'
```

Harness responses include a `session_id`. Reuse it to continue the same session.

### MCP tools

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

BridgeLLM exposes structured endpoints for runtime-created Type 3 tools:

```text
GET  /v1/tools
POST /v1/tools/define
POST /v1/tools/run
POST /v1/tools/stop
POST /v1/tools/undefine
```

A tool is defined, activated, and then becomes model-visible inside its Harness session.

See **[ARCHITECTURE.md](ARCHITECTURE.md)** for the full Type 3 lifecycle.

## Reasoning and sessions

`reasoning` is optional. When omitted, the configured model/provider uses its default.

A Harness session keeps the reasoning mode it started with. Dynamic Cordis tools are also tied to their active Harness session/runtime context.

## Reproducibility

BridgeLLM reconstructs the tested environment from pinned inputs:

- `versions.env` — Python, Node, pnpm, Harness repository, and exact Harness commit;
- `requirements.lock` — exact Python package versions;
- Harness's committed pnpm lockfile;
- `.runtime/` — built locally from the pinned Harness source.

Generated dependencies and runtime artifacts are not committed.

## Project layout

```text
bridgellm/
├── app/
├── assets/
├── harness/
├── tools/
├── workspace/
├── ARCHITECTURE.md
├── README.md
├── setup.sh
├── run.sh
├── versions.env
├── requirements.lock
└── .env.example
```

## Documentation

- **[ARCHITECTURE.md](ARCHITECTURE.md)** — architecture, execution paths, Type 1/2/3 tooling, sessions, Cordis lifecycle, runtime composition, and reproducibility.
- **README.md** — installation, configuration, and common API usage.

## Status

**BridgeLLM v1 core is complete:** direct inference, Harness sessions, reasoning passthrough, Type 1 tools, MCP Type 2 tools, Cordis Type 3 tools, structured Type 3 REST endpoints, and reproducible local setup.

Dynamic Cordis tools are currently runtime/session scoped. Durable recreation across service restarts can be added as a future enhancement.
