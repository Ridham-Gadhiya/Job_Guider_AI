import json
import re

import cloudscraper
import requests
from bs4 import BeautifulSoup
from services.scraper.base_scraper import BaseScraper


class NaukriScraper(BaseScraper):
    def scrape(self, url: str) -> dict:
        fetch_error = None
        data = {}

        try:
            html = self._fetch_html(url)
            data = self._parse_html(html, url)
        except Exception as exc:
            fetch_error = exc

        if not self._has_usable_data(data):
            try:
                html = self._fetch_html_with_browser(url)
                data = self._parse_html(html, url)
            except Exception as exc:
                fetch_error = exc

        if not self._has_usable_data(data):
            detail = f" Last error: {fetch_error}" if fetch_error else ""
            raise Exception(
                "Could not extract job data from Naukri. The page may require "
                "login, be bot-blocked, or Naukri may have changed its markup."
                f"{detail}"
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
            raise Exception(f"Naukri returned status code {response.status_code}")

        if self._looks_blocked(response.text):
            raise Exception("Naukri blocked the request before job content loaded.")

        return response.text

    def _fetch_html_with_browser(self, url: str) -> str:
        from seleniumbase import SB

        with SB(uc=True, headless2=True, incognito=True) as sb:
            sb.uc_open_with_reconnect(url, 4)
            sb.sleep(4)
            title = sb.get_title().lower()

            if self._looks_blocked(title):
                raise Exception("Naukri blocked the browser request.")

            return sb.get_page_source()

    def _parse_html(self, html: str, url: str) -> dict:
        soup = BeautifulSoup(html or "", "html.parser")

        structured = self._extract_structured_data(soup)
        title = structured.get("title") or self._text_first(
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
        description = structured.get("description") or self._text_first(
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

        return bool(
            title not in (None, "", "No Title")
            or company not in (None, "", "No Company")
            or description
        )

    def _looks_blocked(self, html_or_title: str) -> bool:
        value = (html_or_title or "").lower()
        return any(
            marker in value
            for marker in (
                "access denied",
                "captcha",
                "security check",
                "just a moment",
            )
        )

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
