# BridgeLLM

A tiny API bridge for using the same LLM directly or through DeepSeek Harness.

```text
Your App
   |
   v
BridgeLLM
   |
   +----> Direct ------> LLM
   |
   +----> Harness -----> LLM
              |
              +---- tools
              +---- sessions
              +---- agent loop
```

## Goal

BridgeLLM does one thing:

> Give applications a simple API for using an LLM directly or through DeepSeek Harness.

No frontend.

No database.

No workflow framework.

No provider-specific application code.

---

# Providers

BridgeLLM supports three simple provider modes:

```text
custom
openai
deepseek
```

## Custom

Use this for local or self-hosted OpenAI-compatible APIs.

Examples:

- vLLM
- local gateways
- private OpenAI-compatible servers
- compatible cloud gateways

Example:

```env
LLM_PROVIDER=custom

LLM_BASE_URL=http://127.0.0.1:8000/v1
LLM_API_KEY=local
LLM_MODEL=qwen38
```

---

## OpenAI

```env
LLM_PROVIDER=openai

LLM_BASE_URL=https://api.openai.com/v1
LLM_API_KEY=YOUR_KEY
LLM_MODEL=YOUR_MODEL
```

Harness uses its provider catalog for the OpenAI route.

---

## DeepSeek

```env
LLM_PROVIDER=deepseek

LLM_BASE_URL=https://api.deepseek.com
LLM_API_KEY=YOUR_KEY
LLM_MODEL=YOUR_MODEL
```

Harness uses its provider catalog for the DeepSeek route.

---

# Reasoning

BridgeLLM does not force a reasoning level.

This is intentional.

Different models and providers support different reasoning systems.

For example, one model may support:

```text
low
medium
xhigh
```

while another may use a different set.

BridgeLLM leaves the provider/model default untouched.

Provider-specific reasoning controls can be added later without changing the BridgeLLM API.

---

# Install

```bash
git clone YOUR_REPO_URL
cd bridgellm

python3 -m venv .venv
source .venv/bin/activate

pip install -r requirements.txt

cp .env.example .env
```

Edit `.env`.

---

# Run

```bash
uvicorn app.main:app \
  --host 127.0.0.1 \
  --port 8080
```

BridgeLLM is now available at:

```text
http://127.0.0.1:8080
```

---

# Health

```bash
curl http://127.0.0.1:8080/health
```

Response:

```json
{
  "status": "ok"
}
```

---

# Direct LLM

```bash
curl http://127.0.0.1:8080/v1/direct \
  -H "Content-Type: application/json" \
  -d '{
    "message":"What is 20 + 22?"
  }'
```

Flow:

```text
App
 |
 v
BridgeLLM
 |
 v
LLM
```

---

# Harness

```bash
curl http://127.0.0.1:8080/v1/harness \
  -H "Content-Type: application/json" \
  -d '{
    "message":"Inspect the workspace and summarize its files."
  }'
```

Flow:

```text
App
 |
 v
BridgeLLM
 |
 v
DeepSeek Harness
 |
 +-- tools
 +-- sessions
 +-- agent loop
 |
 v
LLM
```

Response:

```json
{
  "answer": "...",
  "session_id": "session-..."
}
```

---

# Continue a session

Use the returned session ID:

```bash
curl http://127.0.0.1:8080/v1/harness \
  -H "Content-Type: application/json" \
  -d '{
    "message":"Continue the previous task.",
    "session_id":"session-..."
  }'
```

---

# Workspace

Harness tools operate inside:

```env
HARNESS_WORKSPACE=./workspace
```

Example:

```text
workspace/
├── data.csv
├── project/
└── notes.txt
```

Then you can ask:

```text
Inspect data.csv and summarize it.
```

---

# Tool types

BridgeLLM currently experiments with three types of Harness tools.

## 1. Built-in tools

Provided by Harness.

Examples:

```text
bash
str_replace_editor
```

## 2. Project tools

Provided by an external project or service.

MCP is the preferred direction for this.

## 3. Dynamic tools

Harness can dynamically define and activate Cordis packages that register new tools during a session.

---

# Configuration

```env
LLM_PROVIDER=custom

LLM_BASE_URL=http://127.0.0.1:8000/v1
LLM_API_KEY=local
LLM_MODEL=qwen38
LLM_MAX_TOKENS=4096

SYSTEM_PROMPT=You are a helpful assistant.

HARNESS_CONTEXT_WINDOW=262144
HARNESS_WORKSPACE=./workspace
HARNESS_SESSION_ROOT=./.sessions
```

---

# Security

The current Harness configuration exposes Bash and file-editing capabilities.

Keep BridgeLLM on localhost unless you add proper authentication and isolation.

Do not point the Harness workspace at files the agent should not access or modify.

---

# Project structure

```text
bridgellm/
├── app/
│   ├── __init__.py
│   ├── config.py
│   ├── direct.py
│   ├── harness.py
│   └── main.py
│
├── harness/
│   └── config.cordis.yml
│
├── workspace/
│
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

That's BridgeLLM.
