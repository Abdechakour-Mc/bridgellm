from openai import OpenAI

from app.config import Settings


class DirectRunner:
    def __init__(self, settings: Settings):
        self.settings = settings

        self.client = OpenAI(
            base_url=settings.llm_base_url,
            api_key=settings.llm_api_key,
        )

    def run(
        self,
        message: str,
        reasoning: str | None = None,
    ) -> str:

        request = {
            "model": self.settings.llm_model,
            "messages": [
                {
                    "role": "system",
                    "content": self.settings.system_prompt,
                },
                {
                    "role": "user",
                    "content": message,
                },
            ],
            "max_tokens": self.settings.llm_max_tokens,
        }

        # Only send reasoning_effort when the caller asks for it.
        #
        # If reasoning is omitted, the provider/model keeps
        # its normal default behavior.
        if reasoning is not None:
            request["reasoning_effort"] = reasoning

        response = self.client.chat.completions.create(
            **request
        )

        return (
            response.choices[0].message.content
            or ""
        )