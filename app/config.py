from dataclasses import dataclass
from pathlib import Path
import os

from dotenv import load_dotenv


ROOT = Path(__file__).resolve().parent.parent

DEFAULT_HARNESS_RUNTIME = (
    ROOT
    / ".runtime"
    / "dsh-jsonrpc-agent-pkg-linux-x64"
)

load_dotenv(ROOT / ".env")


def resolve_path(value: str) -> Path:
    path = Path(value).expanduser()

    if path.is_absolute():
        return path

    return (ROOT / path).resolve()


@dataclass(frozen=True)
class Settings:
    llm_provider: str
    llm_base_url: str
    llm_api_key: str
    llm_model: str
    llm_max_tokens: int

    system_prompt: str

    harness_context_window: int
    harness_workspace: Path
    harness_session_root: Path
    harness_config: Path
    harness_runtime: Path


def get_settings() -> Settings:
    runtime = os.getenv(
        "HARNESS_RUNTIME",
        str(DEFAULT_HARNESS_RUNTIME),
    )

    return Settings(
        llm_provider=os.getenv(
            "LLM_PROVIDER",
            "custom",
        ),

        llm_base_url=os.getenv(
            "LLM_BASE_URL",
            "http://127.0.0.1:8000/v1",
        ).rstrip("/"),

        llm_api_key=os.getenv(
            "LLM_API_KEY",
            "local",
        ),

        llm_model=os.getenv(
            "LLM_MODEL",
            "qwen38",
        ),

        llm_max_tokens=int(
            os.getenv(
                "LLM_MAX_TOKENS",
                "4096",
            )
        ),

        system_prompt=os.getenv(
            "SYSTEM_PROMPT",
            "You are a helpful assistant.",
        ),

        harness_context_window=int(
            os.getenv(
                "HARNESS_CONTEXT_WINDOW",
                "262144",
            )
        ),

        harness_workspace=resolve_path(
            os.getenv(
                "HARNESS_WORKSPACE",
                "./workspace",
            )
        ),

        harness_session_root=resolve_path(
            os.getenv(
                "HARNESS_SESSION_ROOT",
                "./.sessions",
            )
        ),

        harness_config=(
            ROOT
            / "harness"
            / "config.cordis.yml"
        ),

        harness_runtime=resolve_path(
            runtime
        ),
    )