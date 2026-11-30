"""Small structured-output wrapper around the current google-genai SDK."""
from __future__ import annotations

import json
import os
from typing import Any, Type


class GeminiError(RuntimeError):
    pass


def call(system_prompt: str, user_payload: str, schema: Any, *, model: str | None = None,
         temperature: float = 0.2, max_output_tokens: int = 4096, api_key: str | None = None) -> Any:
    """Call Gemini once, retrying a malformed structured response exactly once."""
    try:
        from google import genai
        from google.genai import types
    except ImportError as exc:
        raise GeminiError("google-genai is required for live research") from exc
    key = api_key or os.getenv("GEMINI_API_KEY")
    chosen_model = model or os.getenv("GEMINI_MODEL_MAIN")
    if not key or not chosen_model:
        raise GeminiError("GEMINI_API_KEY and GEMINI_MODEL_MAIN are required")
    client = genai.Client(api_key=key)
    schema_type = schema.model_json_schema() if hasattr(schema, "model_json_schema") else schema
    last_error: Exception | None = None
    for _ in range(2):
        try:
            response = client.models.generate_content(
                model=chosen_model,
                contents=user_payload,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    temperature=temperature,
                    max_output_tokens=max_output_tokens,
                    response_mime_type="application/json",
                    response_schema=schema_type,
                ),
            )
            parsed = json.loads(response.text)
            return schema.model_validate(parsed) if hasattr(schema, "model_validate") else parsed
        except Exception as exc:  # SDK errors vary across releases; expose one safe stage error.
            last_error = exc
    raise GeminiError("Gemini returned invalid structured output after retry") from last_error

