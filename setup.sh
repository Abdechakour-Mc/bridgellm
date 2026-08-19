#!/usr/bin/env bash

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

VERSIONS_FILE="$ROOT/versions.env"
LOCK_FILE="$ROOT/requirements.lock"

TOOLCHAIN_DIR="$ROOT/.toolchain"
CACHE_DIR="$TOOLCHAIN_DIR/cache"

VENDOR_DIR="$ROOT/.vendor"
HARNESS_DIR="$VENDOR_DIR/deepseek-harness"

RUNTIME_DIR="$ROOT/.runtime"
RUNTIME_NAME="dsh-jsonrpc-agent-pkg-linux-x64"
RUNTIME_PATH="$RUNTIME_DIR/$RUNTIME_NAME"
RUNTIME_MARKER="$RUNTIME_DIR/.harness-commit"

VENV_DIR="$ROOT/.venv"


die() {
    echo
    echo "ERROR: $*" >&2
    exit 1
}


info() {
    echo
    echo "==> $*"
}


# ---------------------------------------------------------
# Load pinned versions
# ---------------------------------------------------------

[ -f "$VERSIONS_FILE" ] \
    || die "Missing versions.env"

[ -f "$LOCK_FILE" ] \
    || die "Missing requirements.lock"

# shellcheck disable=SC1090
source "$VERSIONS_FILE"


# ---------------------------------------------------------
# Supported platform
# ---------------------------------------------------------

OS="$(uname -s)"
ARCH="$(uname -m)"

if [ "$OS" != "Linux" ]; then
    die "BridgeLLM setup currently supports Linux only."
fi

if [ "$ARCH" != "x86_64" ]; then
    die "BridgeLLM setup currently supports Linux x86_64 only."
fi

if [ "$HARNESS_RUNTIME_TARGET" != "node24-linux-x64" ]; then
    die "Unsupported HARNESS_RUNTIME_TARGET: $HARNESS_RUNTIME_TARGET"
fi


# ---------------------------------------------------------
# Required system commands
# ---------------------------------------------------------

for command in \
    curl \
    git \
    tar \
    sha256sum
do
    command -v "$command" >/dev/null 2>&1 \
        || die "Required system command not found: $command"
done


# ---------------------------------------------------------
# Python
# ---------------------------------------------------------

find_python() {
    local candidate
    local version

    if [ -n "${PYTHON_BIN:-}" ]; then
        if [ ! -x "$PYTHON_BIN" ]; then
            die "PYTHON_BIN does not exist: $PYTHON_BIN"
        fi

        version="$(
            "$PYTHON_BIN" \
                -c 'import platform; print(platform.python_version())'
        )"

        if [ "$version" != "$PYTHON_VERSION" ]; then
            die \
                "PYTHON_BIN is Python $version, " \
                "but BridgeLLM is pinned to Python $PYTHON_VERSION"
        fi

        echo "$PYTHON_BIN"
        return
    fi

    for candidate in python3.12 python3; do
        if ! command -v "$candidate" >/dev/null 2>&1; then
            continue
        fi

        version="$(
            "$candidate" \
                -c 'import platform; print(platform.python_version())'
        )"

        if [ "$version" = "$PYTHON_VERSION" ]; then
            command -v "$candidate"
            return
        fi
    done

    die \
        "Python $PYTHON_VERSION is required. " \
        "Set PYTHON_BIN=/path/to/python if it is installed elsewhere."
}


PYTHON="$(find_python)"

info "Python $PYTHON_VERSION"
echo "$PYTHON"


# ---------------------------------------------------------
# Local Node
# ---------------------------------------------------------
#
# Node is downloaded into this repo.
# We do not depend on system Node, nvm, or Corepack.
#

NODE_ARCHIVE="node-v${NODE_VERSION}-linux-x64.tar.xz"
NODE_URL="https://nodejs.org/dist/v${NODE_VERSION}/${NODE_ARCHIVE}"
NODE_SHASUMS_URL="https://nodejs.org/dist/v${NODE_VERSION}/SHASUMS256.txt"

NODE_DIR="$TOOLCHAIN_DIR/node-v${NODE_VERSION}-linux-x64"
NODE_BIN="$NODE_DIR/bin/node"
NPM_BIN="$NODE_DIR/bin/npm"

mkdir -p \
    "$TOOLCHAIN_DIR" \
    "$CACHE_DIR"


if [ ! -x "$NODE_BIN" ]; then
    info "Downloading Node $NODE_VERSION"

    curl \
        --fail \
        --location \
        --retry 3 \
        --output "$CACHE_DIR/$NODE_ARCHIVE" \
        "$NODE_URL"

    curl \
        --fail \
        --location \
        --retry 3 \
        --output "$CACHE_DIR/SHASUMS256.txt" \
        "$NODE_SHASUMS_URL"

    info "Verifying Node download"

    (
        cd "$CACHE_DIR"

        grep "  ${NODE_ARCHIVE}\$" SHASUMS256.txt \
            | sha256sum --check -
    )

    info "Extracting Node"

    tar \
        -xJf "$CACHE_DIR/$NODE_ARCHIVE" \
        -C "$TOOLCHAIN_DIR"
fi


ACTUAL_NODE_VERSION="$(
    "$NODE_BIN" --version | sed 's/^v//'
)"

if [ "$ACTUAL_NODE_VERSION" != "$NODE_VERSION" ]; then
    die \
        "Expected Node $NODE_VERSION, " \
        "found $ACTUAL_NODE_VERSION"
fi

export PATH="$NODE_DIR/bin:$PATH"

info "Node $NODE_VERSION"
node --version


# ---------------------------------------------------------
# Local pnpm
# ---------------------------------------------------------
#
# pnpm is also installed locally.
# No global npm install and no Corepack dependency.
#

PNPM_DIR="$TOOLCHAIN_DIR/pnpm-$PNPM_VERSION"
PNPM_BIN="$PNPM_DIR/node_modules/.bin/pnpm"


install_pnpm() {
    rm -rf "$PNPM_DIR"

    mkdir -p "$PNPM_DIR"

    info "Installing pnpm $PNPM_VERSION"

    "$NPM_BIN" install \
        --no-audit \
        --no-fund \
        --prefix "$PNPM_DIR" \
        "pnpm@$PNPM_VERSION"
}


if [ ! -x "$PNPM_BIN" ]; then
    install_pnpm
fi


ACTUAL_PNPM_VERSION="$("$PNPM_BIN" --version)"

if [ "$ACTUAL_PNPM_VERSION" != "$PNPM_VERSION" ]; then
    install_pnpm

    ACTUAL_PNPM_VERSION="$("$PNPM_BIN" --version)"
fi


if [ "$ACTUAL_PNPM_VERSION" != "$PNPM_VERSION" ]; then
    die \
        "Expected pnpm $PNPM_VERSION, " \
        "found $ACTUAL_PNPM_VERSION"
fi

export PATH="$PNPM_DIR/node_modules/.bin:$PATH"

info "pnpm $PNPM_VERSION"
pnpm --version


# ---------------------------------------------------------
# Python virtual environment
# ---------------------------------------------------------

if [ -x "$VENV_DIR/bin/python" ]; then
    VENV_PYTHON_VERSION="$(
        "$VENV_DIR/bin/python" \
            -c 'import platform; print(platform.python_version())'
    )"

    if [ "$VENV_PYTHON_VERSION" != "$PYTHON_VERSION" ]; then
        info "Recreating virtual environment"
        rm -rf "$VENV_DIR"
    fi
fi


if [ ! -x "$VENV_DIR/bin/python" ]; then
    info "Creating virtual environment"

    "$PYTHON" -m venv "$VENV_DIR"
fi


info "Installing pinned Python dependencies"

"$VENV_DIR/bin/python" \
    -m pip install \
    --disable-pip-version-check \
    -r "$LOCK_FILE"


# ---------------------------------------------------------
# DeepSeek Harness source
# ---------------------------------------------------------

mkdir -p "$VENDOR_DIR"


if [ ! -d "$HARNESS_DIR/.git" ]; then
    info "Cloning DeepSeek Harness"

    git clone \
        "$DEEPSEEK_HARNESS_REPO" \
        "$HARNESS_DIR"
fi


info "Checking out pinned Harness commit"

git -C "$HARNESS_DIR" fetch \
    origin \
    "$DEEPSEEK_HARNESS_COMMIT"

git -C "$HARNESS_DIR" checkout \
    --detach \
    "$DEEPSEEK_HARNESS_COMMIT"

git -C "$HARNESS_DIR" reset \
    --hard \
    "$DEEPSEEK_HARNESS_COMMIT"


ACTUAL_HARNESS_COMMIT="$(
    git -C "$HARNESS_DIR" rev-parse HEAD
)"

if [ "$ACTUAL_HARNESS_COMMIT" != "$DEEPSEEK_HARNESS_COMMIT" ]; then
    die \
        "Expected Harness commit $DEEPSEEK_HARNESS_COMMIT, " \
        "found $ACTUAL_HARNESS_COMMIT"
fi


# ---------------------------------------------------------
# Build Harness runtime
# ---------------------------------------------------------

NEEDS_RUNTIME_BUILD=1

if \
    [ -x "$RUNTIME_PATH" ] \
    && [ -f "$RUNTIME_MARKER" ] \
    && [ "$(cat "$RUNTIME_MARKER")" = "$DEEPSEEK_HARNESS_COMMIT" ]
then
    NEEDS_RUNTIME_BUILD=0
fi


if [ "$NEEDS_RUNTIME_BUILD" -eq 1 ]; then
    info "Installing pinned Harness dependencies"

    (
        cd "$HARNESS_DIR"

        "$PNPM_BIN" install \
            --frozen-lockfile
    )

    info "Building Harness runtime"

    (
        cd "$HARNESS_DIR"

        "$PNPM_BIN" exec tsx \
            scripts/build-exe-for-python-sdk.ts \
            --targets="$HARNESS_RUNTIME_TARGET"
    )

    BUILT_RUNTIME="$HARNESS_DIR/dist-exe/$RUNTIME_NAME"

    [ -x "$BUILT_RUNTIME" ] \
        || die "Harness runtime build did not produce $BUILT_RUNTIME"

    mkdir -p "$RUNTIME_DIR"

    cp \
        "$BUILT_RUNTIME" \
        "$RUNTIME_PATH"

    chmod +x "$RUNTIME_PATH"

    printf '%s\n' \
        "$DEEPSEEK_HARNESS_COMMIT" \
        > "$RUNTIME_MARKER"
else
    info "Harness runtime already matches pinned commit"
fi


# ---------------------------------------------------------
# Runtime directories
# ---------------------------------------------------------

mkdir -p \
    "$ROOT/workspace" \
    "$ROOT/.sessions"


# ---------------------------------------------------------
# Environment
# ---------------------------------------------------------

if [ ! -f "$ROOT/.env" ]; then
    info "Creating .env from .env.example"

    cp \
        "$ROOT/.env.example" \
        "$ROOT/.env"
fi


# ---------------------------------------------------------
# Smoke checks
# ---------------------------------------------------------

info "Running local smoke checks"

"$VENV_DIR/bin/python" - <<PY
from pathlib import Path

from deepseek_harness import DeepSeekHarness
import fastapi
import mcp
import openai
import uvicorn

runtime = Path(r"$RUNTIME_PATH")

if not runtime.is_file():
    raise SystemExit(
        f"Missing Harness runtime: {runtime}"
    )

print("Python imports: OK")
print("Harness runtime: OK")
PY


# ---------------------------------------------------------
# Done
# ---------------------------------------------------------

echo
echo "BridgeLLM setup complete."
echo
echo "Runtime:"
echo "  $RUNTIME_PATH"
echo
echo "Harness commit:"
echo "  $DEEPSEEK_HARNESS_COMMIT"
echo
echo "Next:"
echo "  1. Edit .env if needed"
echo "  2. Run ./run.sh"
echo