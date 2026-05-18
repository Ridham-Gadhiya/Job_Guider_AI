import json
import os
import re

import cloudscraper
import requests
from bs4 import BeautifulSoup
from services.scraper.base_scraper import BaseScraper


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

    def _fetch_html(self, url: str) -> str:
        headers = self._headers()
        scraper = cloudscraper.create_scraper()

        try:
            response = scraper.get(url, headers=headers, timeout=20)
        except Exception:
            response = requests.get(url, headers=headers, timeout=20)

        if response.status_code != 200:
            raise NaukriScraperError(
                "Naukri returned HTTP "
                f"{response.status_code} during static fetch"
            )

        block_reason = self._block_reason(response.text)
        if block_reason:
            raise NaukriScraperError(
                "Naukri served an anti-bot/login page during static fetch "
                f"({block_reason})."
            )

        return response.text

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
            "captcha": "captcha",
            "security check": "security check",
            "just a moment": "challenge page",
            "login/register": "login wall",
            "login to apply": "login wall",
            "please verify": "verification page",
        }

        for marker, reason in markers.items():
            if marker in value:
                return reason

        return None

    def _headers(self) -> dict:
        return {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            ),
            "Accept": (
                "text/html,application/xhtml+xml,application/xml;q=0.9,"
                "image/avif,image/webp,*/*;q=0.8"
            ),
            "Accept-Language": "en-US,en;q=0.9",
            "Cache-Control": "no-cache",
            "Pragma": "no-cache",
            "Referer": "https://www.naukri.com/",
        }
