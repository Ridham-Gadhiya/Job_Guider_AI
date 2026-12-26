import ipaddress
from urllib.parse import urlparse

ALLOWED_SCRAPER_HOSTS = (
    "linkedin.com",
    "indeed.com",
    "naukri.com",
    "remotive.com",
    "arbeitnow.com",
    "remoteok.com",
    "jobicy.com",
    "himalayas.app",
    "boards-api.greenhouse.io",
    "api.lever.co",
)


def _is_blocked_ip(host: str) -> bool:
    try:
        ip = ipaddress.ip_address(host)
        return ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved
    except ValueError:
        return False


def validate_safe_http_url(url: str) -> str:
    """Validate that a URL is a safe public http/https URL (used for redirects & links)."""
    raw = (url or "").strip()
    if not raw:
        raise ValueError("URL is required.")

    parsed = urlparse(raw)
    if parsed.scheme.lower() not in {"http", "https"}:
        raise ValueError("Only http and https URLs are allowed.")

    host = (parsed.hostname or "").lower().rstrip(".")
    if not host or host in {"localhost", "127.0.0.1", "0.0.0.0", "::1"}:
        raise ValueError("URL host is not allowed.")

    if _is_blocked_ip(host):
        raise ValueError("Private or loopback IP addresses are not allowed.")

    return raw


def is_safe_http_url(url: str | None) -> bool:
    if not url:
        return False
    try:
        validate_safe_http_url(url)
        return True
    except ValueError:
        return False


def validate_scraper_url(url: str) -> str:
    """Strict SSRF-safe validation ensuring URL belongs to an allowlisted job board."""
    clean = validate_safe_http_url(url)
    host = (urlparse(clean).hostname or "").lower().rstrip(".")

    for allowed in ALLOWED_SCRAPER_HOSTS:
        if host == allowed or host.endswith(f".{allowed}"):
            return clean

    raise ValueError(
        "Unsupported job URL domain. Allowed domains: linkedin.com, indeed.com, naukri.com."
    )


def extract_source_from_url(url: str) -> str:
    host = (urlparse(url or "").hostname or "").lower().rstrip(".")
    if host == "linkedin.com" or host.endswith(".linkedin.com"):
        return "LinkedIn"
    if host == "indeed.com" or host.endswith(".indeed.com"):
        return "Indeed"
    if host == "naukri.com" or host.endswith(".naukri.com"):
        return "Naukri"
    return "Other"
