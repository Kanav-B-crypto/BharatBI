"""A small wrapper around the Groq API, with the same generate() as GeminiClient."""
import os

from dotenv import load_dotenv

from src.database import PROJECT_ROOT

# gpt-oss models think before answering; these settings keep that short and hidden
REASONING_MODELS = ("openai/gpt-oss",)


class GroqClient:
    def __init__(self):
        load_dotenv(PROJECT_ROOT / ".env")
        api_key = os.getenv("GROQ_API_KEY", "")
        if not api_key or api_key.startswith("put-your"):
            raise SystemExit("Open the .env file and put your Groq key in GROQ_API_KEY.")
        from groq import Groq   # imported here so the rest of the project works without it
        # The SDK itself retries rate limits (429), server errors (5xx) and dropped
        # connections with a growing wait, so no retry loop is needed here.
        self._client = Groq(api_key=api_key, timeout=60, max_retries=3)
        self.model = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")

    def generate(self, system: str, prompt: str) -> str:
        """Send one request and return the reply text."""
        options = dict(
            model=self.model,
            messages=[{"role": "system", "content": system},
                      {"role": "user", "content": prompt}],
            temperature=0,
            max_completion_tokens=2000,   # includes the model's hidden reasoning tokens
        )
        if self.model.startswith(REASONING_MODELS):
            options.update(reasoning_effort="low", include_reasoning=False)
        response = self._client.chat.completions.create(**options)
        return response.choices[0].message.content or ""
