"""Unified on-demand structured JSON LLM client with:
  - Token, latency & cost telemetry (parsed from Gemini/OpenAI usage metadata)
  - Stateful cooldown circuit breaker (3 consecutive failures -> 60s open window)
  - Automatic fallback to local deterministic baseline

Used ONLY for high-value generative tasks (Resume Audit prose, per-job Action Plan).
High-volume ingestion and search ranking run 100% locally using ML/heuristics to
respect free-tier LLM rate limits.
"""
from __future__ import annotations

import json
import re
import threading
import time
from dataclasses import dataclass, field
from typing import Any

import requests

from app.core.config import settings
from app.core.logger import logger

# Approximate production USD prices per 1M tokens for cost-comparison telemetry
_MODEL_PRICING_PER_1M: dict[str, tuple[float, float]] = {
    "gemini-2.0-flash": (0.10, 0.40),
    "gemini-1.5-flash": (0.075, 0.30),
    "gpt-4o-mini": (0.15, 0.60),
    "gpt-4o": (2.50, 10.00),
}

_CIRCUIT_FAILURE_THRESHOLD = 3
_CIRCUIT_COOLDOWN_SECONDS = 60.0


@dataclass
class ProviderCircuit:
    failures: int = 0
    open_until: float = 0.0

    def state(self, now: float | None = None) -> str:
        t = time.monotonic() if now is None else now
        if self.open_until > t:
            return "open"
        if self.failures >= _CIRCUIT_FAILURE_THRESHOLD:
            return "half_open"
        return "closed"

    def allow_request(self, now: float | None = None) -> bool:
        return self.state(now) != "open"

    def record_success(self) -> None:
        self.failures = 0
        self.open_until = 0.0

    def record_failure(self, now: float | None = None) -> None:
        t = time.monotonic() if now is None else now
        self.failures += 1
        if self.failures >= _CIRCUIT_FAILURE_THRESHOLD:
            self.open_until = t + _CIRCUIT_COOLDOWN_SECONDS


@dataclass
class CallTelemetry:
    provider: str = "deterministic"
    model: str = "deterministic"
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    latency_ms: float = 0.0
    used_fallback: bool = False
    estimated_cost_usd: float = 0.0
    circuit_state: str = "closed"
    cache_hit: bool = False
    extra: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "provider": self.provider,
            "model": self.model,
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "total_tokens": self.total_tokens,
            "latency_ms": round(self.latency_ms, 2),
            "used_fallback": self.used_fallback,
            "estimated_cost_usd": round(self.estimated_cost_usd, 6),
            "circuit_state": self.circuit_state,
            "cache_hit": self.cache_hit,
        }


_LOCK = threading.Lock()
_CIRCUITS: dict[str, ProviderCircuit] = {}
_LAST_TELEMETRY = CallTelemetry()


def _get_circuit(name: str) -> ProviderCircuit:
    with _LOCK:
        if name not in _CIRCUITS:
            _CIRCUITS[name] = ProviderCircuit()
        return _CIRCUITS[name]


def reset_circuits() -> None:
    """Reset all circuit breakers (used in tests and benchmarks)."""
    with _LOCK:
        _CIRCUITS.clear()


def get_last_telemetry() -> dict[str, Any]:
    with _LOCK:
        return _LAST_TELEMETRY.to_dict()


def _set_last_telemetry(t: CallTelemetry) -> None:
    global _LAST_TELEMETRY
    with _LOCK:
        _LAST_TELEMETRY = t


def estimate_cost_usd(model: str, prompt_tokens: int, completion_tokens: int) -> float:
    low = (model or "").lower()
    in_price, out_price = (0.0, 0.0)
    for prefix, rates in _MODEL_PRICING_PER_1M.items():
        if prefix in low:
            in_price, out_price = rates
            break
    return (prompt_tokens * in_price + completion_tokens * out_price) / 1_000_000.0


def _extract_json_object(raw: str) -> dict[str, Any]:
    text = (raw or "").strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    parsed = json.loads(text)
    if not isinstance(parsed, dict):
        raise ValueError("LLM did not return a JSON object.")
    return parsed


def _call_gemini(system_prompt: str, user_prompt: str, max_tokens: int) -> tuple[dict[str, Any], int, int, str]:
    api_key = settings.GEMINI_API_KEY
    model = settings.GEMINI_MODEL
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    payload = {
        "system_instruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
        "generationConfig": {
            "temperature": 0.2,
            "maxOutputTokens": max_tokens,
            "responseMimeType": "application/json",
        },
    }
    resp = requests.post(
        url,
        params={"key": api_key},
        json=payload,
        timeout=settings.AI_TIMEOUT_SECONDS,
    )
    resp.raise_for_status()
    data = resp.json()
    text = data["candidates"][0]["content"]["parts"][0]["text"]
    usage = data.get("usageMetadata") or {}
    prompt_tok = int(usage.get("promptTokenCount") or 0)
    comp_tok = int(usage.get("candidatesTokenCount") or 0)
    return _extract_json_object(text), prompt_tok, comp_tok, model


def _call_openai_compatible(system_prompt: str, user_prompt: str, max_tokens: int) -> tuple[dict[str, Any], int, int, str]:
    url = f"{settings.AI_API_BASE}/chat/completions"
    model = settings.AI_MODEL
    payload = {
        "model": model,
        "temperature": 0.2,
        "max_tokens": max_tokens,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    }
    headers = {
        "Authorization": f"Bearer {settings.AI_API_KEY}",
        "Content-Type": "application/json",
    }
    resp = requests.post(url, json=payload, headers=headers, timeout=settings.AI_TIMEOUT_SECONDS)
    resp.raise_for_status()
    data = resp.json()
    content = data["choices"][0]["message"]["content"]
    usage = data.get("usage") or {}
    prompt_tok = int(usage.get("prompt_tokens") or 0)
    comp_tok = int(usage.get("completion_tokens") or 0)
    return _extract_json_object(content), prompt_tok, comp_tok, model


def generate_structured_json(
    *,
    system_prompt: str,
    user_prompt: str,
    max_tokens: int = 700,
) -> tuple[dict[str, Any] | None, str, bool]:
    """Attempt structured LLM JSON generation with circuit breaker and telemetry.

    Returns:
        (parsed_dict_or_None, provider_name, used_fallback)
    """
    start = time.perf_counter()
    pref = settings.AI_PROVIDER
    candidates: list[tuple[str, Any]] = []

    if pref == "deterministic":
        _set_last_telemetry(
            CallTelemetry(latency_ms=(time.perf_counter() - start) * 1000.0)
        )
        return None, "deterministic", False

    if pref in ("auto", "gemini") and settings.GEMINI_API_KEY:
        candidates.append(("gemini", _call_gemini))
    if pref in ("auto", "openai") and settings.AI_API_KEY:
        candidates.append(("openai-compatible", _call_openai_compatible))

    if not candidates:
        _set_last_telemetry(
            CallTelemetry(latency_ms=(time.perf_counter() - start) * 1000.0)
        )
        return None, "deterministic", False

    any_open = False
    for name, fn in candidates:
        circuit = _get_circuit(name)
        if not circuit.allow_request():
            any_open = True
            logger.info("LLM provider '%s' skipped (circuit open).", name)
            continue
        try:
            parsed, prompt_tok, comp_tok, model = fn(system_prompt, user_prompt, max_tokens)
            circuit.record_success()
            elapsed_ms = (time.perf_counter() - start) * 1000.0
            _set_last_telemetry(
                CallTelemetry(
                    provider=name,
                    model=model,
                    prompt_tokens=prompt_tok,
                    completion_tokens=comp_tok,
                    total_tokens=prompt_tok + comp_tok,
                    latency_ms=elapsed_ms,
                    used_fallback=False,
                    estimated_cost_usd=estimate_cost_usd(model, prompt_tok, comp_tok),
                    circuit_state=circuit.state(),
                )
            )
            return parsed, name, False
        except Exception as exc:
            circuit.record_failure()
            logger.warning(
                "LLM provider '%s' failed (failures=%d, state=%s): %s",
                name,
                circuit.failures,
                circuit.state(),
                exc,
            )

    elapsed_ms = (time.perf_counter() - start) * 1000.0
    _set_last_telemetry(
        CallTelemetry(
            provider="deterministic",
            model="deterministic",
            latency_ms=elapsed_ms,
            used_fallback=True,
            circuit_state="open" if any_open else "closed",
        )
    )
    return None, "deterministic", True
