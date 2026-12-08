"""One small client for free-tier or open-weight models behind OpenAI-compatible endpoints.

The run only uses free options: Groq free tier, Google Gemini free tier, or a local Ollama model.
Every call is counted (calls, tokens, seconds) so the AI Disclosure numbers come from real runs.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Optional

PROVIDERS: dict[str, dict[str, Any]] = {
    "groq": {
        "label": "Groq (free tier)",
        "base_url": "https://api.groq.com/openai/v1",
        "model": "openai/gpt-oss-120b",  # Groq retired llama-3.3-70b-versatile on 2026-08-16; this is its recommended replacement
        "key_env": "GROQ_API_KEY",
        # gpt-oss is a reasoning model: low effort keeps a run inside the free plan's 8K tokens/minute
        "extra_body": {"reasoning_effort": "low"},
    },
    "gemini": {
        "label": "Google Gemini (free tier)",
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai/",
        "model": "gemini-3.5-flash-lite",  # pinned: fast and reliable on the free tier (checked 2026-12-01)
        "key_env": "GEMINI_API_KEY",
    },
    "ollama": {
        "label": "Ollama (local, open-weight, offline)",
        "base_url": os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1"),
        "model": "llama3.1:8b",
        "key_env": "",
    },
}

CACHE_DIR = Path(os.getenv("DISCONFIRM_CACHE_DIR", ".cache/llm"))


class LLMError(RuntimeError):
    """A failure the UI can show to the founder as-is."""


@dataclass
class Usage:
    calls: int = 0
    cached_calls: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    seconds: float = 0.0
    retries: int = 0
    log: list[dict[str, Any]] = field(default_factory=list)

    @property
    def total_tokens(self) -> int:
        return self.prompt_tokens + self.completion_tokens

    def reset(self) -> None:
        self.__init__()  # type: ignore[misc]


class LLM:
    def __init__(
        self,
        provider: str = "groq",
        model: Optional[str] = None,
        api_key: Optional[str] = None,
        use_cache: bool = True,
        temperature: float = 0.1,
    ) -> None:
        if provider not in PROVIDERS:
            raise LLMError(f"Unknown provider '{provider}'. Choose one of: {', '.join(PROVIDERS)}")
        cfg = PROVIDERS[provider]
        self.provider = provider
        self.model = model or cfg["model"]
        self.temperature = temperature
        self.use_cache = use_cache
        self.usage = Usage()
        self.on_retry: Optional[Callable[[str], None]] = None  # lets the UI say "retrying…" instead of sitting silent
        key = api_key or (os.getenv(cfg["key_env"]) if cfg["key_env"] else "ollama")
        if not key:
            raise LLMError(
                f"No API key for {cfg['label']}. Set {cfg['key_env']} in .env, paste a free key in the "
                "sidebar, or switch to Ollama to run fully offline."
            )
        from openai import OpenAI  # imported lazily so tests can run without network config

        self._client = OpenAI(base_url=cfg["base_url"], api_key=key, timeout=90, max_retries=0)

    # ------------------------------------------------------------------ public
    def json(self, system: str, user: str, step: str = "", max_tokens: int = 4096) -> dict[str, Any]:
        """Ask for a JSON object. Retries once with a repair prompt if the reply is not valid JSON."""
        messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
        text = self._complete(messages, step, max_tokens)
        try:
            return parse_json_object(text)
        except ValueError:
            self.usage.retries += 1
            messages += [
                {"role": "assistant", "content": text},
                {"role": "user", "content": "That was not a valid JSON object. Reply with only the corrected JSON object."},
            ]
            text = self._complete(messages, step + ":repair", max_tokens)
            try:
                return parse_json_object(text)
            except ValueError as exc:
                raise LLMError(f"The model did not return valid JSON for step '{step}'.") from exc

    # ----------------------------------------------------------------- private
    def _complete(self, messages: list[dict[str, str]], step: str, max_tokens: int) -> str:
        key = hashlib.sha256(
            json.dumps([self.provider, self.model, self.temperature, messages], sort_keys=True).encode()
        ).hexdigest()
        cache_file = CACHE_DIR / f"{key}.json"
        if self.use_cache and cache_file.exists():
            self.usage.cached_calls += 1
            self.usage.log.append({"step": step, "cached": True})
            return json.loads(cache_file.read_text())["text"]

        from openai import APIConnectionError, APIStatusError, APITimeoutError, InternalServerError, RateLimitError

        label = PROVIDERS[self.provider]["label"]
        delay = 4.0
        attempts = 5  # free tiers limit tokens per minute, so the waits below add up to about a minute
        for attempt in range(attempts):
            started = time.time()
            try:
                resp = self._client.chat.completions.create(
                    model=self.model,
                    messages=messages,  # type: ignore[arg-type]
                    temperature=self.temperature,
                    max_tokens=max_tokens,
                    response_format={"type": "json_object"},
                    **({"extra_body": PROVIDERS[self.provider]["extra_body"]} if "extra_body" in PROVIDERS[self.provider] else {}),
                )
                break
            except (RateLimitError, InternalServerError, APITimeoutError) as exc:
                # free tiers rate-limit and are sometimes overloaded (503) or slow: back off and retry
                if attempt == attempts - 1:
                    if isinstance(exc, RateLimitError):
                        msg = f"{label} rate limit reached."
                    elif isinstance(exc, APITimeoutError):
                        msg = f"{label} did not answer in time."
                    else:
                        msg = f"{label} is temporarily overloaded ({exc.status_code})."
                    hint = " Steps that already finished are cached, so trying again won't repeat them." if self.use_cache else ""
                    raise LLMError(msg + " Wait a minute, or switch provider or model in the sidebar." + hint) from exc
                self.usage.retries += 1
                wait = delay
                if isinstance(exc, RateLimitError):  # use the provider's own "retry after" hint when it gives one
                    try:
                        wait = min(max(float(exc.response.headers.get("retry-after", "")), 1.0), 65.0)
                    except (TypeError, ValueError, AttributeError):
                        pass
                if self.on_retry:
                    self.on_retry(f"{label} is busy or rate-limited. Retrying in {wait:.0f} s…")
                time.sleep(wait)
                delay *= 2
            except APIConnectionError as exc:
                hint = " Is Ollama running (`ollama serve`)?" if self.provider == "ollama" else ""
                raise LLMError(f"Could not reach {PROVIDERS[self.provider]['label']}.{hint}") from exc
            except APIStatusError as exc:
                raise LLMError(f"{PROVIDERS[self.provider]['label']} returned an error ({exc.status_code}): {exc.message}") from exc

        elapsed = time.time() - started
        text = resp.choices[0].message.content or ""
        u = resp.usage
        pt, ct = (u.prompt_tokens, u.completion_tokens) if u else (0, 0)
        self.usage.calls += 1
        self.usage.prompt_tokens += pt or 0
        self.usage.completion_tokens += ct or 0
        self.usage.seconds += elapsed
        self.usage.log.append({"step": step, "cached": False, "prompt_tokens": pt, "completion_tokens": ct, "seconds": round(elapsed, 2)})
        if self.use_cache:
            CACHE_DIR.mkdir(parents=True, exist_ok=True)
            cache_file.write_text(json.dumps({"text": text}))
        return text


def parse_json_object(text: str) -> dict[str, Any]:
    """Parse a JSON object, tolerating ```json fences or prose around it."""
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text)
    try:
        obj = json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start == -1 or end <= start:
            raise ValueError("no JSON object found")
        try:
            obj = json.loads(text[start : end + 1])
        except json.JSONDecodeError as exc:
            raise ValueError(str(exc)) from exc
    if not isinstance(obj, dict):
        raise ValueError("JSON is not an object")
    return obj


def available_providers() -> list[str]:
    """Providers that can run right now without the user pasting a key."""
    return [p for p, c in PROVIDERS.items() if not c["key_env"] or os.getenv(c["key_env"])]
