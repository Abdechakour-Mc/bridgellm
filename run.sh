#!/usr/bin/env bash

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

VENV_PYTHON="$ROOT/.venv/bin/python"

RUNTIME="$ROOT/.runtime/dsh-jsonrpc-agent-pkg-linux-x64"


if [ ! -x "$VENV_PYTHON" ]; then
    echo "BridgeLLM is not set up."
    echo
    echo "Run:"
    echo "  bash setup.sh"
    exit 1
fi


if [ ! -x "$RUNTIME" ]; then
    echo "Harness runtime is missing."
    echo
    echo "Run:"
    echo "  bash setup.sh"
    exit 1
fi


cd "$ROOT"


exec "$VENV_PYTHON" \
    -m uvicorn \
    app.main:app \
    --host "${BRIDGELLM_HOST:-127.0.0.1}" \
    --port "${BRIDGELLM_PORT:-8080}"