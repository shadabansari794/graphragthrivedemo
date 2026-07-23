"""Thin wrapper over the Groq client (OpenAI-compatible) serving open-source models.

Centralises model selection, retries, and structured (tool-use) output so the rest of the codebase
never touches the raw SDK. Raises a clear error if used without a key; callers that must degrade
gracefully should check ``get_settings().has_groq`` first.

Groq exposes an OpenAI-style Chat Completions API, so structured output is obtained via
function/tool calling (``tool_choice`` pins the model to a single tool whose ``parameters`` are the
requested JSON schema), mirroring the Anthropic tool-use pattern this module previously used.
"""
from __future__ import annotations

import json
from typing import Any

from tenacity import retry, stop_after_attempt, wait_exponential

from common.logging import get_logger
from common.settings import Settings, get_settings

log = get_logger("llm")


class LLMUnavailableError(RuntimeError):
    """Raised when an LLM call is attempted without GROQ_API_KEY."""


class LLMClient:
    """Small facade over the Groq SDK with text + structured helpers."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self._client: Any | None = None

    @property
    def client(self) -> Any:
        if self._client is None:
            if not self.settings.has_groq:
                raise LLMUnavailableError(
                    "GROQ_API_KEY is not set; cannot make LLM calls. "
                    "Set it in .env or check get_settings().has_groq before calling."
                )
            from groq import Groq  # imported lazily so offline tests need no SDK network

            self._client = Groq(
                api_key=self.settings.groq_api_key,
                base_url=self.settings.groq_base_url,
            )
        return self._client

    @staticmethod
    def _messages(prompt: str, system: str | None) -> list[dict[str, Any]]:
        msgs: list[dict[str, Any]] = []
        if system:
            msgs.append({"role": "system", "content": system})
        msgs.append({"role": "user", "content": prompt})
        return msgs

    @retry(stop=stop_after_attempt(6), wait=wait_exponential(multiplier=2, min=5, max=90))
    def complete(
        self,
        prompt: str,
        *,
        model: str | None = None,
        system: str | None = None,
        max_tokens: int = 2048,
        temperature: float = 0.7,
    ) -> str:
        """Return plain text for a single-turn prompt."""
        resp = self.client.chat.completions.create(
            model=model or self.settings.gen_model,
            messages=self._messages(prompt, system),
            max_tokens=max_tokens,
            temperature=temperature,
        )
        return resp.choices[0].message.content or ""

    @retry(stop=stop_after_attempt(6), wait=wait_exponential(multiplier=2, min=5, max=90))
    def structured(
        self,
        prompt: str,
        *,
        tool_name: str,
        tool_description: str,
        input_schema: dict[str, Any],
        model: str | None = None,
        system: str | None = None,
        max_tokens: int = 4096,
        temperature: float = 0.0,
    ) -> dict[str, Any]:
        """Force typed JSON output via tool-use. Returns the tool call's arguments dict.

        The model is compelled to call ``tool_name`` (via ``tool_choice``), so the returned value
        conforms to ``input_schema``. Arguments come back as a JSON string in the OpenAI-style API,
        so we parse them here.
        """
        from groq import BadRequestError

        tool = {
            "type": "function",
            "function": {
                "name": tool_name,
                "description": tool_description,
                "parameters": input_schema,
            },
        }
        try:
            resp = self.client.chat.completions.create(
                model=model or self.settings.extract_model,
                messages=self._messages(prompt, system),
                max_tokens=max_tokens,
                temperature=temperature,
                tools=[tool],
                tool_choice={"type": "function", "function": {"name": tool_name}},
            )
        except BadRequestError as exc:
            # Groq raises code=tool_use_failed when the forced tool call comes back malformed
            # (typically truncated JSON on long outputs). JSON mode is more forgiving: same
            # schema, but the model emits a plain JSON object we parse ourselves.
            if "tool_use_failed" not in str(exc):
                raise
            log.warning("tool call failed for %s; falling back to JSON mode", tool_name)
            return self._structured_json_mode(
                prompt, tool_description=tool_description, input_schema=input_schema,
                model=model, system=system, max_tokens=max_tokens, temperature=temperature,
            )
        tool_calls = resp.choices[0].message.tool_calls or []
        for call in tool_calls:
            if call.function.name == tool_name:
                return json.loads(call.function.arguments)
        raise RuntimeError(
            f"Model did not call tool {tool_name!r}; got: {resp.choices[0].message!r}"
        )

    def _structured_json_mode(
        self,
        prompt: str,
        *,
        tool_description: str,
        input_schema: dict[str, Any],
        model: str | None,
        system: str | None,
        max_tokens: int,
        temperature: float,
    ) -> dict[str, Any]:
        """Fallback structured output via Groq JSON mode (``response_format: json_object``)."""
        schema_note = (
            f"\n\nRespond with a single JSON object ({tool_description}) conforming exactly to "
            f"this JSON schema — no prose, no markdown:\n{json.dumps(input_schema)}"
        )
        resp = self.client.chat.completions.create(
            model=model or self.settings.extract_model,
            messages=self._messages(prompt + schema_note, system),
            max_tokens=max_tokens,
            temperature=temperature,
            response_format={"type": "json_object"},
        )
        return json.loads(resp.choices[0].message.content or "{}")

    @staticmethod
    def parse_json(text: str) -> Any:
        """Best-effort JSON extraction from a text response (fenced or bare)."""
        text = text.strip()
        if text.startswith("```"):
            text = text.split("```", 2)[1]
            if text.startswith("json"):
                text = text[4:]
        return json.loads(text.strip())


# Backwards-compatible alias: the facade was named ``ClaudeClient`` when it wrapped Anthropic.
ClaudeClient = LLMClient
