"""Picks the language model from LLM_PROVIDER in .env: groq (default) or gemini."""
import os

from dotenv import load_dotenv

from src.database import PROJECT_ROOT


def make_llm():
    load_dotenv(PROJECT_ROOT / ".env")
    provider = os.getenv("LLM_PROVIDER", "groq").strip().lower()
    if provider == "groq":
        from src.ai.groq_client import GroqClient
        return GroqClient()
    if provider == "gemini":
        from src.ai.gemini_client import GeminiClient
        return GeminiClient()
    raise SystemExit(f"LLM_PROVIDER must be 'groq' or 'gemini', not '{provider}'.")
