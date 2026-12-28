"""Extractor for any OpenAI-compatible chat endpoint (Gemini free tier, Ollama, Groq, OpenRouter).

Provider is picked from environment variables:
  GEMINI_API_KEY   -> Google Gemini (default model gemini-2.5-flash, override with EXTRACT_MODEL)
  LLM_BASE_URL + LLM_API_KEY -> any other provider (set EXTRACT_MODEL too)
  nothing set      -> local Ollama at http://localhost:11434/v1 (default model llama3.1:8b)

Uses JSON mode and the same prompts (v1/v2) as the Anthropic extractor, with the
output schema described in the system prompt. Output is validated by the same
`validate` function, so scoring is identical across providers.
"""
import json
import os
import re
import time

from .llm import FEW_SHOT_V2, SYSTEM_V1, SYSTEM_V2, validate

SCHEMA_HINT = """
Respond with ONLY a JSON object with exactly these keys:
{"plaintiff": string|null, "defendant": string|null, "incident_date": "YYYY-MM-DD"|null,
 "letter_date": "YYYY-MM-DD"|null, "injuries": [string], "medical_expenses": number|null,
 "demand_amount": number|null}
Dates must be YYYY-MM-DD. Amounts must be plain numbers (no $ or commas)."""

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"


def parse_json(content: str) -> dict:
    """Parse a model reply as JSON, tolerating ```json fences or surrounding text."""
    content = (content or "").strip()
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", content, flags=re.S)
        if not m:
            raise ValueError(f"no JSON object in model reply: {content[:200]!r}")
        return json.loads(m.group(0))


def provider_config():
    if os.environ.get("GEMINI_API_KEY"):
        return GEMINI_URL, os.environ["GEMINI_API_KEY"], "gemini-2.5-flash"
    if os.environ.get("LLM_BASE_URL"):
        return os.environ["LLM_BASE_URL"], os.environ.get("LLM_API_KEY", "none"), "gpt-4o-mini"
    return "http://localhost:11434/v1", "ollama", "llama3.1:8b"


class OpenAICompatExtractor:
    def __init__(self, prompt_version="v1", model=None, client=None, max_retries=6, pause=0.0):
        self.prompt_version = prompt_version
        base_url, key, default_model = provider_config()
        self.model = model or os.environ.get("EXTRACT_MODEL", default_model)
        if client is None:
            from openai import OpenAI  # lazy import
            client = OpenAI(base_url=base_url, api_key=key)
        self.client = client
        self.max_retries = max_retries
        self.pause = pause

    def system_prompt(self):
        base = SYSTEM_V1 if self.prompt_version == "v1" else SYSTEM_V2 + "\n\n" + FEW_SHOT_V2
        return base + "\n" + SCHEMA_HINT

    def extract(self, text: str) -> dict:
        last = None
        for attempt in range(self.max_retries):
            try:
                kwargs = dict(
                    model=self.model, temperature=0,
                    response_format={"type": "json_object"},
                    messages=[{"role": "system", "content": self.system_prompt()},
                              {"role": "user", "content": text}],
                )
                effort = os.environ.get("EXTRACT_REASONING")  # e.g. "low" to speed up thinking models
                if effort:
                    kwargs["reasoning_effort"] = effort
                resp = self.client.chat.completions.create(**kwargs)
                out = validate(parse_json(resp.choices[0].message.content))
                if self.pause:
                    time.sleep(self.pause)
                return out
            except Exception as e:  # rate limits (429), transient errors, bad JSON
                last = e
                print(f"  attempt {attempt + 1}/{self.max_retries} failed: {type(e).__name__}: {str(e)[:200]}", flush=True)
                time.sleep(min(2 ** attempt * 2, 30))
        raise RuntimeError(f"extraction failed after {self.max_retries} attempts: {last}")
