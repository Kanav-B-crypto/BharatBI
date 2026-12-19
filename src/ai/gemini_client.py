"""A small wrapper around the Gemini API."""
import os
import time

from dotenv import load_dotenv

from src.database import PROJECT_ROOT

# Errors worth retrying: rate limits, a slow or overloaded server, or a dropped connection.
RETRYABLE = ("429", "RESOURCE_EXHAUSTED", "500", "503", "504", "DEADLINE_EXCEEDED",
             "UNAVAILABLE", "INTERNAL", "RemoteProtocolError", "ReadTimeout",
             "ConnectError", "timed out", "peer closed")


class GeminiClient:
    def __init__(self):
        load_dotenv(PROJECT_ROOT / ".env")
        api_key = os.getenv("GEMINI_API_KEY", "")
        if not api_key or api_key.startswith("put-your"):
            raise SystemExit("Open the .env file and put your Gemini key in GEMINI_API_KEY.")
        from google import genai   # imported here so the rest of the project works without it
        from google.genai import types
        self._types = types
        # Give up on a single request after 120 seconds instead of waiting forever.
        self._client = genai.Client(api_key=api_key,
                                    http_options=types.HttpOptions(timeout=120_000))
        self.model = os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite")

    def generate(self, system: str, prompt: str, retries: int = 3) -> str:
        """Send one request. Temporary errors are retried after 10, 20 and 30 seconds."""
        config = self._types.GenerateContentConfig(system_instruction=system, temperature=0)
        for attempt in range(retries + 1):
            try:
                response = self._client.models.generate_content(
                    model=self.model, contents=prompt, config=config)
                return response.text or ""
            except Exception as error:   # the SDK's error classes change between versions
                message = f"{type(error).__name__}: {error}"
                if attempt == retries or not any(word in message for word in RETRYABLE):
                    raise
                print(f"  Gemini temporary error, retrying in {10 * (attempt + 1)}s ({message[:80]})")
                time.sleep(10 * (attempt + 1))
        return ""