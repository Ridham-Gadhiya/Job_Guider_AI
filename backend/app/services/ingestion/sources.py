"""Public zero-key job API connectors (Remotive, Arbeitnow, RemoteOK, Jobicy, Himalayas, Greenhouse)."""
from __future__ import annotations

from typing import Any

import requests

from app.core.url_safety import is_safe_http_url

REMOTIVE_URL = "https://remotive.com/api/remote-jobs"
ARBEITNOW_URL = "https://www.arbeitnow.com/api/job-board-api"
REMOTEOK_URL = "https://remoteok.com/api"
JOBICY_URL = "https://jobicy.com/api/v2/remote-jobs"
HIMALAYAS_URL = "https://himalayas.app/jobs/api"

_HEADERS = {"User-Agent": "JobAI/2.0 (https://github.com/Ridham-Gadhiya/Job_Guider_AI)"}
_TIMEOUT = 15


def _map_job_type(raw: str | None) -> str | None:
    value = (raw or "").strip().lower()
    if not value:
        return None
    if "intern" in value:
        return "Internship"
    if "part" in value:
        return "Part-time"
    if "contract" in value:
        return "Contract"
    if "freelance" in value:
        return "Freelance"
    if "full" in value:
        return "Full-time"
    return None


def normalize_remotive(item: dict[str, Any]) -> dict[str, Any] | None:
    url = str(item.get("url") or "").strip()
    title = str(item.get("title") or "").strip()
    if not url or not title or not is_safe_http_url(url):
        return None
    tags = ", ".join(str(t).strip() for t in (item.get("tags") or []) if t)
    desc = str(item.get("description") or "").strip()
    return {
        "title": title,
        "company": str(item.get("company_name") or "Unknown Company").strip(),
        "location": str(item.get("candidate_required_location") or "Remote").strip(),
        "salary": str(item.get("salary") or "").strip()[:120] or None,
        "source": "Remotive",
        "source_url": url,
        "description": f"{desc}\n{tags}".strip() if tags else desc,
        "job_type": _map_job_type(item.get("job_type")),
        "is_remote": True,
    }


def normalize_arbeitnow(item: dict[str, Any]) -> dict[str, Any] | None:
    url = str(item.get("url") or "").strip()
    title = str(item.get("title") or "").strip()
    if not url or not title or not is_safe_http_url(url):
        return None
    tags = ", ".join(str(t).strip() for t in (item.get("tags") or []) if t)
    desc = str(item.get("description") or "").strip()
    job_types = item.get("job_types") or []
    return {
        "title": title,
        "company": str(item.get("company_name") or "Unknown Company").strip(),
        "location": str(item.get("location") or ("Remote" if item.get("remote") else "Unspecified")).strip(),
        "salary": None,
        "source": "Arbeitnow",
        "source_url": url,
        "description": f"{desc}\n{tags}".strip() if tags else desc,
        "job_type": _map_job_type(str(job_types[0]) if job_types else None),
        "is_remote": bool(item.get("remote")),
    }


def normalize_remoteok(item: dict[str, Any]) -> dict[str, Any] | None:
    if not isinstance(item, dict):
        return None
    url = str(item.get("url") or item.get("apply_url") or "").strip()
    title = str(item.get("position") or "").strip()
    if not url or not title or not is_safe_http_url(url):
        return None
    tags = ", ".join(str(t).strip() for t in (item.get("tags") or []) if t)
    desc = str(item.get("description") or "").strip()
    sal_min, sal_max = item.get("salary_min"), item.get("salary_max")
    salary = f"${int(sal_min):,} - ${int(sal_max):,} / year" if sal_min and sal_max else None
    return {
        "title": title,
        "company": str(item.get("company") or "Unknown Company").strip(),
        "location": str(item.get("location") or "Remote").strip(),
        "salary": salary,
        "source": "RemoteOK",
        "source_url": url,
        "description": f"{desc}\n{tags}".strip() if tags else desc,
        "job_type": None,
        "is_remote": True,
    }


def normalize_jobicy(item: dict[str, Any]) -> dict[str, Any] | None:
    url = str(item.get("url") or "").strip()
    title = str(item.get("jobTitle") or "").strip()
    if not url or not title or not is_safe_http_url(url):
        return None
    sal_min, sal_max = item.get("annualSalaryMin"), item.get("annualSalaryMax")
    currency = str(item.get("salaryCurrency") or "USD").strip()
    salary = f"{currency} {sal_min} - {sal_max} / year" if sal_min and sal_max else None
    raw_type = item.get("jobType")
    if isinstance(raw_type, list):
        raw_type = raw_type[0] if raw_type else None
    desc = str(item.get("jobDescription") or item.get("jobExcerpt") or "").strip()
    return {
        "title": title,
        "company": str(item.get("companyName") or "Unknown Company").strip(),
        "location": str(item.get("jobGeo") or "Remote").strip(),
        "salary": salary,
        "source": "Jobicy",
        "source_url": url,
        "description": desc,
        "job_type": _map_job_type(str(raw_type) if raw_type else None),
        "is_remote": True,
    }


def normalize_himalayas(item: dict[str, Any]) -> dict[str, Any] | None:
    url = str(item.get("applicationLink") or item.get("guid") or "").strip()
    title = str(item.get("title") or "").strip()
    if not url or not title or not is_safe_http_url(url):
        return None
    sal_min, sal_max = item.get("minSalary"), item.get("maxSalary")
    currency = str(item.get("currency") or "USD").strip()
    salary = f"{currency} {sal_min} - {sal_max} / year" if sal_min and sal_max else None
    locs = item.get("locationRestrictions") or []
    location = ", ".join(str(x) for x in locs[:3] if x) if isinstance(locs, list) and locs else "Remote"
    desc = str(item.get("description") or item.get("excerpt") or "").strip()
    return {
        "title": title,
        "company": str(item.get("companyName") or "Unknown Company").strip(),
        "location": location,
        "salary": salary,
        "source": "Himalayas",
        "source_url": url,
        "description": desc,
        "job_type": _map_job_type(item.get("employmentType")),
        "is_remote": True,
    }


def normalize_greenhouse(item: dict[str, Any], board_slug: str) -> dict[str, Any] | None:
    url = str(item.get("absolute_url") or "").strip()
    title = str(item.get("title") or "").strip()
    if not url or not title or not is_safe_http_url(url):
        return None
    loc = (item.get("location") or {}).get("name") if isinstance(item.get("location"), dict) else None
    return {
        "title": title,
        "company": board_slug.replace("-", " ").title(),
        "location": str(loc or "Unspecified").strip(),
        "salary": None,
        "source": "Greenhouse",
        "source_url": url,
        "description": str(item.get("content") or "").strip(),
        "job_type": None,
        "is_remote": "remote" in str(loc or "").lower(),
    }


def fetch_remotive(limit: int, search: str | None = None) -> list[dict[str, Any]]:
    params: dict[str, Any] = {"limit": limit}
    if search:
        params["search"] = search
    r = requests.get(REMOTIVE_URL, params=params, headers=_HEADERS, timeout=_TIMEOUT)
    r.raise_for_status()
    return [n for item in (r.json().get("jobs") or []) if (n := normalize_remotive(item))][:limit]


def fetch_arbeitnow(limit: int) -> list[dict[str, Any]]:
    r = requests.get(ARBEITNOW_URL, headers=_HEADERS, timeout=_TIMEOUT)
    r.raise_for_status()
    return [n for item in (r.json().get("data") or []) if (n := normalize_arbeitnow(item))][:limit]


def fetch_remoteok(limit: int) -> list[dict[str, Any]]:
    r = requests.get(REMOTEOK_URL, headers=_HEADERS, timeout=_TIMEOUT)
    r.raise_for_status()
    items = r.json() if isinstance(r.json(), list) else []
    return [n for item in items if (n := normalize_remoteok(item))][:limit]


def fetch_jobicy(limit: int, tag: str | None = None) -> list[dict[str, Any]]:
    params: dict[str, Any] = {"count": min(max(limit, 1), 50)}
    if tag:
        params["tag"] = tag
    r = requests.get(JOBICY_URL, params=params, headers=_HEADERS, timeout=_TIMEOUT)
    r.raise_for_status()
    return [n for item in (r.json().get("jobs") or []) if (n := normalize_jobicy(item))][:limit]


def fetch_himalayas(limit: int) -> list[dict[str, Any]]:
    r = requests.get(HIMALAYAS_URL, params={"limit": min(max(limit, 1), 50)}, headers=_HEADERS, timeout=_TIMEOUT)
    r.raise_for_status()
    return [n for item in (r.json().get("jobs") or []) if (n := normalize_himalayas(item))][:limit]


def fetch_greenhouse(board_slug: str, limit: int = 20) -> list[dict[str, Any]]:
    url = f"https://boards-api.greenhouse.io/v1/boards/{board_slug}/jobs"
    r = requests.get(url, params={"content": "true"}, headers=_HEADERS, timeout=_TIMEOUT)
    r.raise_for_status()
    items = r.json().get("jobs") or []
    return [n for item in items if (n := normalize_greenhouse(item, board_slug))][:limit]
