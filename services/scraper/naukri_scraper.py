import json
import os
import re
import time
import random

from bs4 import BeautifulSoup
from services.scraper.base_scraper import BaseScraper

try:
    from curl_cffi import requests as cffi_requests
    _CURL_CFFI_AVAILABLE = True
except ImportError:
    import requests as cffi_requests  # fallback — no TLS impersonation
    _CURL_CFFI_AVAILABLE = False


class NaukriScraperError(Exception):
    pass


class NaukriScraper(BaseScraper):
    def scrape(self, url: str) -> dict:
        errors = []
        data = {}

        try:
            html = self._fetch_html(url)
            data = self._parse_html(html, url)
        except Exception as exc:
            errors.append(f"static fetch: {exc}")

        if not self._has_usable_data(data) and self._browser_fallback_enabled():
            try:
                html = self._fetch_html_with_browser(url)
                data = self._parse_html(html, url)
            except Exception as exc:
                errors.append(f"browser fetch: {exc}")
        elif not self._has_usable_data(data):
            errors.append(
                "browser fetch: disabled. Set ENABLE_BROWSER_SCRAPER=true only "
                "on a Render plan with enough memory for Chrome."
            )

        if not self._has_usable_data(data):
            detail = " | ".join(errors) if errors else "no title or description found"
            raise NaukriScraperError(
                "Naukri scrape failed: no usable job title or description was "
                f"available. Details: {detail}"
            )

        return data

    # curl_cffi impersonation targets — rotate across Chrome versions
    # Must match targets supported by curl_cffi 0.7.4 (chrome99..chrome124)
    _IMPERSONATE_TARGETS = ["chrome124", "chrome120", "chrome119", "chrome116"]

    def _fetch_html(self, url: str) -> str:
        """
        Uses curl_cffi to impersonate a real Chrome TLS/HTTP2 fingerprint,
        which bypasses Naukri's Cloudflare bot-detection without a headless
        browser. Falls back to plain requests if curl_cffi is unavailable.
        """
        last_error: Exception | None = None

        targets = list(self._IMPERSONATE_TARGETS)
        random.shuffle(targets)          # vary order across retries

        for impersonate in targets:
            try:
                response = self._do_request(url, impersonate)
            except Exception as exc:
                last_error = exc
                time.sleep(0.5)
                continue

            if response.status_code != 200:
                last_error = NaukriScraperError(
                    f"Naukri returned HTTP {response.status_code} "
                    f"(impersonate={impersonate})"
                )
                time.sleep(0.5)
                continue

            block_reason = self._block_reason(response.text)
            if block_reason:
                last_error = NaukriScraperError(
                    "Naukri served an anti-bot/login page during static fetch "
                    f"({block_reason})."
                )
                time.sleep(1)
                continue

            return response.text  # success

        raise last_error or NaukriScraperError(
            "Naukri static fetch failed after all retries."
        )

    def _do_request(self, url: str, impersonate: str):
        """Fire a single GET with curl_cffi (TLS impersonation) or plain requests."""
        headers = self._headers(impersonate)

        if _CURL_CFFI_AVAILABLE:
            session = cffi_requests.Session(impersonate=impersonate)
            return session.get(url, headers=headers, timeout=25)

        # Plain-requests fallback (no TLS impersonation)
        import requests as _requests
        return _requests.get(url, headers=headers, timeout=25)

    def _fetch_html_with_browser(self, url: str) -> str:
        from seleniumbase import SB

        with SB(uc=True, headless2=True, incognito=True, cft=True) as sb:
            sb.uc_open_with_reconnect(url, 4)
            sb.sleep(4)
            title = sb.get_title()

            block_reason = self._block_reason(title)
            if block_reason:
                raise NaukriScraperError(
                    "Naukri served an anti-bot/login page during browser fetch "
                    f"({block_reason})."
                )

            return sb.get_page_source()

    def _browser_fallback_enabled(self) -> bool:
        # Automatically enable browser fallback locally (when not on Render)
        # since Chrome is fully functional and memory is sufficient.
        if not os.getenv("RENDER"):
            return True
        return os.getenv("ENABLE_BROWSER_SCRAPER", "false").lower() == "true"

    def _parse_html(self, html: str, url: str) -> dict:
        soup = BeautifulSoup(html or "", "html.parser")

        structured = self._extract_structured_data(soup)
        title = structured.get("title") or self._meta_content(
            soup,
            [
                {"property": "og:title"},
                {"name": "title"},
                {"name": "twitter:title"},
            ],
        ) or self._text_first(
            soup,
            [
                "h1",
                '[class*="jd-header-title"]',
                '[class*="job-title"]',
                '[class*="title"]',
            ],
        )
        company = structured.get("company") or self._text_first(
            soup,
            [
                ".comp-name",
                '[class*="comp-name"]',
                '[class*="companyName"]',
                '[class*="company-name"]',
                '[class*="jd-header-comp-name"]',
            ],
        )
        description = structured.get("description") or self._meta_content(
            soup,
            [
                {"property": "og:description"},
                {"name": "description"},
                {"name": "twitter:description"},
            ],
        ) or self._text_first(
            soup,
            [
                ".dang-inner-html",
                '[class*="dang-inner-html"]',
                '[class*="job-desc"]',
                '[class*="description"]',
                "section",
            ],
            separator="\n",
        )
        location = structured.get("location") or self._text_first(
            soup,
            [
                '[class*="location"]',
                '[class*="loc"]',
            ],
        )
        salary = structured.get("salary") or self._text_first(
            soup,
            [
                '[class*="salary"]',
                '[class*="sal"]',
            ],
        )

        # Clean up any leftover list-like formatting, brackets, or isolated dashes
        if location:
            # Remove brackets, single quotes, double quotes
            location = re.sub(r"[\[\]'\"`]", "", location)
            # Remove isolated dashes
            location = re.sub(r"\s*-\s*$", "", location)
            location = re.sub(r"^\s*-\s*", "", location)
            # Remove duplicate locations joined together
            parts = [p.strip() for p in location.split(",") if p.strip()]
            seen = set()
            unique_parts = []
            for p in parts:
                p_lower = p.lower()
                if p_lower not in seen and p_lower != "-":
                    seen.add(p_lower)
                    unique_parts.append(p)
            location = ", ".join(unique_parts) or None

        return {
            "title": title or "No Title",
            "company": company or "No Company",
            "location": location,
            "salary": salary,
            "description": description or "",
            "source_url": url,
        }

    def _extract_structured_data(self, soup: BeautifulSoup) -> dict:
        for script in soup.find_all("script", type="application/ld+json"):
            raw = script.string or script.get_text()
            if not raw:
                continue

            try:
                payload = json.loads(raw.strip())
            except json.JSONDecodeError:
                continue

            job = self._find_jobposting(payload)
            if job:
                return self._jobposting_to_dict(job)

        return {}

    def _find_jobposting(self, payload):
        if isinstance(payload, list):
            for item in payload:
                found = self._find_jobposting(item)
                if found:
                    return found

        if not isinstance(payload, dict):
            return None

        item_type = payload.get("@type")
        if isinstance(item_type, list):
            is_job = any(str(value).lower() == "jobposting" for value in item_type)
        else:
            is_job = str(item_type).lower() == "jobposting"

        if is_job:
            return payload

        for key in ("@graph", "mainEntity", "itemListElement"):
            found = self._find_jobposting(payload.get(key))
            if found:
                return found

        return None

    def _jobposting_to_dict(self, job: dict) -> dict:
        organization = job.get("hiringOrganization") or {}
        location = self._format_location(job.get("jobLocation"))

        return {
            "title": self._clean_text(job.get("title")),
            "company": self._clean_text(organization.get("name")),
            "description": self._clean_text(job.get("description"), separator="\n"),
            "location": location,
            "salary": self._format_salary(job.get("baseSalary")),
        }

    def _format_location(self, value) -> str | None:
        if isinstance(value, list):
            locations = [self._format_location(item) for item in value]
            return ", ".join(item for item in locations if item) or None

        if not isinstance(value, dict):
            return self._clean_text(value)

        address = value.get("address") or value
        if isinstance(address, str):
            return self._clean_text(address)

        parts = [
            address.get("addressLocality"),
            address.get("addressRegion"),
            address.get("addressCountry"),
        ]
        cleaned_parts = [cleaned for part in parts if (cleaned := self._clean_text(part))]
        return ", ".join(cleaned_parts) or None

    def _format_salary(self, value) -> str | None:
        if not isinstance(value, dict):         
            return self._clean_text(value)

        currency = value.get("currency")
        salary_value = value.get("value")
        if isinstance(salary_value, dict):
            min_value = salary_value.get("minValue")
            max_value = salary_value.get("maxValue")
            unit = salary_value.get("unitText")

            if min_value and max_value:
                salary = f"{min_value} - {max_value}"
            else:
                salary = str(min_value or max_value or "")

            return " ".join(str(part) for part in (currency, salary, unit) if part).strip() or None

        return " ".join(str(part) for part in (currency, salary_value) if part).strip() or None

    def _text_first(self, soup: BeautifulSoup, selectors: list[str], separator: str = " ") -> str | None:
        for selector in selectors:
            tag = soup.select_one(selector)
            text = self._clean_text(tag.get_text(separator=separator) if tag else None, separator=separator)
            if text:
                return text

        return None

    def _meta_content(self, soup: BeautifulSoup, attrs_list: list[dict]) -> str | None:
        for attrs in attrs_list:
            tag = soup.find("meta", attrs=attrs)
            text = self._clean_text(tag.get("content") if tag else None)
            if text:
                return text

        return None

    def _clean_text(self, value, separator: str = " ") -> str | None:
        if value is None:
            return None
        if isinstance(value, list):
            parts = [self._clean_text(item, separator=separator) for item in value]
            return separator.join(p for p in parts if p) or None

        text = BeautifulSoup(str(value), "html.parser").get_text(separator=separator)
        text = re.sub(r"\s+", " ", text).strip()
        return text or None

    def _has_usable_data(self, data: dict) -> bool:
        title = data.get("title")
        company = data.get("company")
        description = data.get("description")

        return bool(title not in (None, "", "No Title") or description)

    def _block_reason(self, html_or_title: str) -> str | None:
        value = (html_or_title or "").lower()
        markers = {
            "access denied": "access denied",
            "security check": "security check",
            "just a moment": "challenge page",
            "login/register": "login wall",
            "login to apply": "login wall",
            "please verify": "verification page",
        }

        for marker, reason in markers.items():
            if marker in value:
                return reason

        # Avoid matching '"showCaptcha":false' / '"showcaptcha":false' as a block marker
        if "captcha" in value:
            norm = value.replace(" ", "").replace("\n", "").replace("\r", "")
            if '"showcaptcha":false' in norm and '"showcaptcha":true' not in norm:
                pass
            else:
                return "captcha"

        return None

    # Map impersonation target → approximate Chrome major version for UA string
    _UA_MAP = {
        "chrome124": "124.0.0.0",
        "chrome120": "120.0.0.0",
        "chrome119": "119.0.0.0",
        "chrome116": "116.0.0.0",
    }

    def _headers(self, impersonate: str = "chrome124") -> dict:
        chrome_ver = self._UA_MAP.get(impersonate, "124.0.0.0")
        major = chrome_ver.split(".")[0]
        return {
            "User-Agent": (
                f"Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                f"AppleWebKit/537.36 (KHTML, like Gecko) "
                f"Chrome/{chrome_ver} Safari/537.36"
            ),
            "Accept": (
                "text/html,application/xhtml+xml,application/xml;q=0.9,"
                "image/avif,image/webp,image/apng,*/*;q=0.8,"
                "application/signed-exchange;v=b3;q=0.7"
            ),
            "Accept-Language": "en-IN,en-GB;q=0.9,en-US;q=0.8,en;q=0.7",
            "Accept-Encoding": "gzip, deflate, br",
            "Cache-Control": "max-age=0",
            "Upgrade-Insecure-Requests": "1",
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "none",
            "Sec-Fetch-User": "?1",
            "Sec-Ch-Ua": f'"Chromium";v="{major}", "Google Chrome";v="{major}", "Not-A.Brand";v="99"',
            "Sec-Ch-Ua-Mobile": "?0",
            "Sec-Ch-Ua-Platform": '"Windows"',
            "Referer": "https://www.naukri.com/",
            "DNT": "1",
        }
