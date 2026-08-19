import sys
from pathlib import Path
from threading import Lock

from deepseek_harness import (
    DeepSeekHarness,
    RunResult,
)

from app.config import Settings


ROOT = Path(__file__).resolve().parent.parent


class HarnessRunner:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.lock = Lock()

        settings.harness_workspace.mkdir(
            parents=True,
            exist_ok=True,
        )

        settings.harness_session_root.mkdir(
            parents=True,
            exist_ok=True,
        )

        self.harnesses: dict[
            str,
            DeepSeekHarness,
        ] = {}

        self.session_reasoning: dict[
            str,
            str | None,
        ] = {}

    def _runtime_key(
        self,
        reasoning: str | None,
    ) -> str:
        return reasoning or "auto"

    def _get_harness(
        self,
        reasoning: str | None,
    ) -> DeepSeekHarness:
        key = self._runtime_key(reasoning)

        if key in self.harnesses:
            return self.harnesses[key]

        env = {
            "BRIDGELLM_LLM_BASE_URL":
                self.settings.llm_base_url,

            "BRIDGELLM_LLM_API_KEY":
                self.settings.llm_api_key,

            "BRIDGELLM_REASONING":
                reasoning or "",

            "BRIDGELLM_MCP_PYTHON":
                sys.executable,

            "BRIDGELLM_MCP_SERVER":
                str(
                    ROOT
                    / "tools"
                    / "demo_mcp.py"
                ),

            "DSH_MODEL":
                self.settings.llm_model,

            "DSH_CONTEXT_WINDOW":
                str(
                    self.settings.harness_context_window
                ),

            "DSH_MAX_TOKENS":
                str(
                    self.settings.llm_max_tokens
                ),

            "DSH_SYSTEM_PROMPT":
                self.settings.system_prompt,

            "DSH_CWD":
                str(
                    self.settings.harness_workspace
                ),

            "DSH_SESSION_ROOT":
                str(
                    self.settings.harness_session_root
                ),
        }

        options = {
            "provider":
                self.settings.llm_provider,

            "model":
                self.settings.llm_model,

            "max_tokens":
                self.settings.llm_max_tokens,

            "cwd":
                str(
                    self.settings.harness_workspace
                ),

            "session_root":
                str(
                    self.settings.harness_session_root
                ),

            "cordis":
                str(
                    self.settings.harness_config
                ),

            "env":
                env,

            "runtime_bin":
                str(
                    self.settings.harness_runtime
                ),
        }

        harness = DeepSeekHarness(
            **options
        )

        self.harnesses[key] = harness

        return harness

    def _resolve_reasoning(
        self,
        session_id: str | None,
        reasoning: str | None,
    ) -> str | None:
        if (
            session_id is None
            or session_id
            not in self.session_reasoning
        ):
            return reasoning

        existing = self.session_reasoning[
            session_id
        ]

        if reasoning is None:
            return existing

        if reasoning != existing:
            raise ValueError(
                "Reasoning cannot be changed inside "
                "an existing Harness session. "
                f"This session uses "
                f"{existing or 'provider default'}."
            )

        return existing

    def run_result(
        self,
        message: str,
        session_id: str | None = None,
        reasoning: str | None = None,
    ) -> RunResult:
        with self.lock:
            reasoning = self._resolve_reasoning(
                session_id,
                reasoning,
            )

            harness = self._get_harness(
                reasoning
            )

            result = harness.run(
                message,
                session_id=session_id,
            )

            self.session_reasoning[
                result.session_id
            ] = reasoning

        if result.finish_reason != "completed":
            raise RuntimeError(
                "Harness run failed: "
                f"finish_reason="
                f"{result.finish_reason or 'unknown'}"
            )

        return result

    def run(
        self,
        message: str,
        session_id: str | None = None,
        reasoning: str | None = None,
    ) -> tuple[str, str]:
        result = self.run_result(
            message=message,
            session_id=session_id,
            reasoning=reasoning,
        )

        answer = result.final_response or ""

        if not answer.strip():
            raise RuntimeError(
                "Harness completed without producing "
                "an assistant response."
            )

        return (
            answer,
            result.session_id,
        )

    def close(self) -> None:
        for harness in self.harnesses.values():
            harness.close()

        self.harnesses.clear()