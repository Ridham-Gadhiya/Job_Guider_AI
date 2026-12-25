from __future__ import annotations

import json
import time
from typing import Protocol

import requests
from pydantic import BaseModel, Field

from app.core.config import settings
from app.core.logger import logger
from app.services.job_guider.prompts import PROMPT_VERSION, SYSTEM_PROMPT, build_user_prompt


class GuidanceSummary(BaseModel):
    headline: str = Field(min_length=1, max_length=300)
    strongest_skills: list[str] = Field(default_factory=list)
    missing_skills: list[str] = Field(default_factory=list)
    action: str = Field(min_length=1, max_length=400)
    full_summary: str = Field(min_length=1, max_length=1200)


class GuidanceMeta(BaseModel):
    provider: str
    prompt_version: str = PROMPT_VERSION
    latency_ms: float
    used_fallback: bool = False
    guardrail_triggered: bool = False
    cited_job_ids: list[int] = Field(default_factory=list)


class GuidanceProvider(Protocol):
    name: str

    def generate(
        self,
        *,
        domain: str,
        user_skills: list[str],
        total_jobs: int,
        missing_skills: list[str],
        cited_job_ids: list[int],
    ) -> tuple[str, str]: ...


class DeterministicProvider:
    name = "deterministic"

    def generate(
        self,
        *,
        domain: str,
        user_skills: list[str],
        total_jobs: int,
        missing_skills: list[str],
        cited_job_ids: list[int],
    ) -> tuple[str, str]:
        if total_jobs >= 20:
            headline = f"You are a strong match for {total_jobs} jobs."
        elif total_jobs >= 5:
            headline = f"You are a good match for {total_jobs} jobs."
        elif total_jobs > 0:
            headline = f"You have {total_jobs} relevant job opportunities."
        else:
            headline = "No strong matches were found yet."

        if missing_skills:
            action = (
                f"Apply to your top matching roles and strengthen {missing_skills[0]} "
                "to unlock more opportunities."
            )
        elif total_jobs > 0:
            action = "Apply to your top matching jobs today."
        else:
            action = "Add more skills to your profile to improve personalized matching."

        return headline, action


class OpenAICompatibleProvider:
    name = "openai-compatible"

    def __init__(self, api_key: str, model: str, api_base: str, timeout: float) -> None:
        self.api_key = api_key
        self.model = model
        self.api_base = api_base
        self.timeout = timeout

    def generate(
        self,
        *,
        domain: str,
        user_skills: list[str],
        total_jobs: int,
        missing_skills: list[str],
        cited_job_ids: list[int],
    ) -> tuple[str, str]:
        url = f"{self.api_base}/chat/completions"
        payload = {
            "model": self.model,
            "temperature": 0.2,
            "max_tokens": 200,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": build_user_prompt(
                        domain=domain,
                        user_skills=user_skills,
                        missing_skills=missing_skills,
                        cited_job_ids=cited_job_ids,
                    ),
                },
            ],
        }
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        response = requests.post(url, json=payload, headers=headers, timeout=self.timeout)
        response.raise_for_status()
        content = response.json()["choices"][0]["message"]["content"]
        parsed = json.loads(content)
        headline = str(parsed["headline"]).strip()[:300]
        action = str(parsed["action"]).strip()[:400]
        if not headline or not action:
            raise ValueError("LLM returned empty headline or action.")
        return headline, action


def get_guidance_provider() -> GuidanceProvider:
    if settings.AI_PROVIDER == "openai" and settings.AI_API_KEY:
        return OpenAICompatibleProvider(
            api_key=settings.AI_API_KEY,
            model=settings.AI_MODEL,
            api_base=settings.AI_API_BASE,
            timeout=settings.AI_TIMEOUT_SECONDS,
        )
    return DeterministicProvider()


def generate_summary_with_fallback(
    *,
    domain: str,
    user_skills: list[str],
    total_jobs: int,
    missing_skills: list[str],
    cited_job_ids: list[int],
    guardrail_triggered: bool,
    provider: GuidanceProvider | None = None,
) -> tuple[GuidanceSummary, GuidanceMeta]:
    start = time.perf_counter()
    active_provider = provider or get_guidance_provider()
    used_fallback = False

    try:
        headline, action = active_provider.generate(
            domain=domain,
            user_skills=user_skills,
            total_jobs=total_jobs,
            missing_skills=missing_skills,
            cited_job_ids=cited_job_ids,
        )
        provider_name = active_provider.name
    except Exception as exc:
        logger.warning(
            "AI provider '%s' failed, falling back to deterministic: %s",
            active_provider.name,
            exc,
        )
        fallback = DeterministicProvider()
        headline, action = fallback.generate(
            domain=domain,
            user_skills=user_skills,
            total_jobs=total_jobs,
            missing_skills=missing_skills,
            cited_job_ids=cited_job_ids,
        )
        provider_name = fallback.name
        used_fallback = True

    top_user_skills = user_skills[:3]
    top_missing = missing_skills[:3]
    strongest_text = (
        f"Your strongest skills: {', '.join(top_user_skills)}."
        if top_user_skills
        else "Add your skills to receive better recommendations."
    )
    missing_text = (
        f"Skills you should learn next: {', '.join(top_missing)}."
        if top_missing
        else "Your profile is well aligned with current opportunities."
    )

    summary = GuidanceSummary(
        headline=headline,
        strongest_skills=top_user_skills,
        missing_skills=top_missing,
        action=action,
        full_summary=f"{headline}\n\n{strongest_text}\n\n{missing_text}\n\nRecommended action: {action}",
    )
    elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
    meta = GuidanceMeta(
        provider=provider_name,
        prompt_version=PROMPT_VERSION,
        latency_ms=elapsed_ms,
        used_fallback=used_fallback,
        guardrail_triggered=guardrail_triggered,
        cited_job_ids=cited_job_ids[:10],
    )
    return summary, meta
