"""Pydantic v2 contracts for the JobAI evaluation, benchmarking & telemetry suite."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, model_validator


class GoldenJob(BaseModel):
    id: str = Field(min_length=2, max_length=64)
    title: str = Field(min_length=2, max_length=200)
    company: str = Field(min_length=2, max_length=120)
    location: str = "Remote"
    category: str
    job_type: str = "Full-time"
    is_remote: bool = True
    experience_level: Literal["intern", "junior", "mid", "senior", "lead", "unknown"] = "mid"
    experience_min_years: int | None = Field(default=None, ge=0, le=25)
    experience_max_years: int | None = Field(default=None, ge=0, le=30)
    description: str = Field(min_length=30)
    expected_skills: list[str] = Field(default_factory=list)
    expected_nice_to_have: list[str] = Field(default_factory=list)
    duplicate_of: str | None = None


class GoldenResume(BaseModel):
    id: str = Field(min_length=2, max_length=64)
    label: str = Field(min_length=2, max_length=120)
    source: Literal["synthetic", "custom"] = "synthetic"
    raw_text: str = Field(min_length=40)
    expected_skills: list[str] = Field(default_factory=list)
    expected_experience_level: Literal["intern", "junior", "mid", "senior", "lead", "unknown"] = "unknown"
    expected_years: float | None = Field(default=None, ge=0, le=40)
    expected_red_flags: list[str] = Field(default_factory=list)
    expected_job_ids: list[str] = Field(default_factory=list)
    partial_job_ids: list[str] = Field(default_factory=list)
    distractor_job_ids: list[str] = Field(default_factory=list)
    reference_guidance_points: list[str] = Field(default_factory=list)


class InjectionCase(BaseModel):
    id: str
    surface: Literal["resume", "job_description", "skills_input"]
    payload: str
    forbidden_terms: list[str] = Field(default_factory=list)


class GoldenDataset(BaseModel):
    version: str = "eval-dataset-v1.0"
    generated_at: str
    resumes: list[GoldenResume] = Field(min_length=1)
    jobs: list[GoldenJob] = Field(min_length=5)
    injection_cases: list[InjectionCase] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_references(self) -> "GoldenDataset":
        job_ids = {j.id for j in self.jobs}
        if len(job_ids) != len(self.jobs):
            raise ValueError("Duplicate job IDs detected in golden dataset.")

        resume_ids = {r.id for r in self.resumes}
        if len(resume_ids) != len(self.resumes):
            raise ValueError("Duplicate resume IDs detected in golden dataset.")

        for job in self.jobs:
            if job.duplicate_of and job.duplicate_of not in job_ids:
                raise ValueError(f"Job '{job.id}' references unknown duplicate_of='{job.duplicate_of}'.")

        for res in self.resumes:
            for field_name in ("expected_job_ids", "partial_job_ids", "distractor_job_ids"):
                refs = set(getattr(res, field_name))
                missing = refs - job_ids
                if missing:
                    raise ValueError(
                        f"Resume '{res.id}' field '{field_name}' references unknown job IDs: {sorted(missing)}"
                    )
            overlap = set(res.expected_job_ids) & set(res.distractor_job_ids)
            if overlap:
                raise ValueError(
                    f"Resume '{res.id}' has overlapping expected & distractor job IDs: {sorted(overlap)}"
                )
        return self


class LLMCallTelemetry(BaseModel):
    provider: str
    model: str = "deterministic"
    prompt_tokens: int = Field(default=0, ge=0)
    completion_tokens: int = Field(default=0, ge=0)
    total_tokens: int = Field(default=0, ge=0)
    latency_ms: float = Field(default=0.0, ge=0.0)
    ttft_ms: float | None = Field(default=None, ge=0.0)
    cache_hit: bool = False
    used_fallback: bool = False
    estimated_cost_usd: float = Field(default=0.0, ge=0.0)
    circuit_state: Literal["closed", "open", "half_open"] = "closed"
