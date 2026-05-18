import os
import shutil
from pathlib import Path

import cloudscraper
import requests
from bs4 import BeautifulSoup
from services.scraper.base_scraper import BaseScraper


class IndeedScraperError(Exception):
    pass


class IndeedScraper(BaseScraper):
    def scrape(self, url: str) -> dict:
        errors = []
        data = {}

        try:
            html = self._fetch_html(url)
            data = self._parse_html(html)
        except Exception as exc:
            errors.append(f"static fetch: {exc}")

        if not self._has_usable_data(data) and self._browser_fallback_enabled():
            try:
                html = self._fetch_html_with_browser(url)
                data = self._parse_html(html)
            except Exception as exc:
                errors.append(f"browser fetch: {self._friendly_browser_error(exc)}")
        elif not self._has_usable_data(data):
            errors.append(
                "browser fetch: disabled. Set ENABLE_BROWSER_SCRAPER=true only "
                "after Chrome is installed on the host."
            )

        if not self._has_usable_data(data):
            detail = " | ".join(errors) if errors else "no title or description found"
            raise IndeedScraperError(
                "Indeed scrape failed: no usable job title or description was "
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

        if response.status_code == 403:
            raise IndeedScraperError(
                "Indeed blocked static scraping with HTTP 403"
            )

        if response.status_code != 200:
            raise IndeedScraperError(
                f"Indeed returned HTTP {response.status_code} during static fetch"
            )

        block_reason = self._block_reason(response.text)
        if block_reason:
            raise IndeedScraperError(
                "Indeed served an anti-bot page during static fetch "
                f"({block_reason})."
            )

        return response.text

    def _fetch_html_with_browser(self, url: str) -> str:
        from seleniumbase import SB

        with SB(uc=True, headless2=True, incognito=True, cft=True) as sb:
            sb.uc_open_with_reconnect(url, 4)
            sb.sleep(3)

            try:
                sb.wait_for_element_present(
                    'div[id="jobDescriptionText"]', timeout=10
                )
            except Exception:
                pass

            title = sb.get_title()
            block_reason = self._block_reason(title)
            if block_reason:
                raise IndeedScraperError(
                    "Indeed served an anti-bot page during browser fetch "
                    f"({block_reason})."
                )

            return sb.get_page_source()

    def _parse_html(self, html: str) -> dict:
        soup = BeautifulSoup(html or "", "html.parser")

        title = (
            soup.find("h1", {"data-testid": "simpleHeader"})
            or soup.find("h1", {"class": lambda c: c and "jobsearch" in c})
            or soup.find("h1")
        )
        company = (
            soup.find("div", {"data-testid": "inlineHeader-companyName"})
            or soup.find("div", {"data-company-name": True})
            or soup.find("a", {"data-testid": "company-name"})
        )
        description = (
            soup.find("div", {"id": "jobDescriptionText"})
            or soup.find("div", {"class": lambda c: c and "jobDescription" in c})
        )

        return {
            "title": title.get_text(strip=True) if title else "No Title",
            "company": company.get_text(strip=True) if company else "No Company",
            "description": (
                description.get_text(separator="\n", strip=True)
                if description
                else ""
            ),
        }

    def _browser_fallback_enabled(self) -> bool:
        value = os.getenv("ENABLE_BROWSER_SCRAPER", "auto").lower()
        if value in {"1", "true", "yes", "on"}:
            return True

        if value in {"0", "false", "no", "off"}:
            return False

        return self._has_usable_browser()

    def _has_usable_browser(self) -> bool:
        executables = [
            "chrome",
            "chrome.exe",
            "chromium",
            "chromium.exe",
            "google-chrome",
            "google-chrome-stable",
        ]
        if any(shutil.which(name) for name in executables):
            return True

        local_app_data = os.getenv("LOCALAPPDATA")
        candidates = [
            Path("C:/Program Files/Google/Chrome/Application/chrome.exe"),
            Path("C:/Program Files (x86)/Google/Chrome/Application/chrome.exe"),
        ]
        if local_app_data:
            candidates.append(
                Path(local_app_data) / "Google/Chrome/Application/chrome.exe"
            )

        return any(path.exists() for path in candidates)

    def _has_usable_data(self, data: dict) -> bool:
        title = data.get("title")
        description = data.get("description")

        return bool(title not in (None, "", "No Title") or description)

    def _block_reason(self, html_or_title: str) -> str | None:
        value = (html_or_title or "").lower()
        markers = {
            "access denied": "access denied",
            "captcha": "captcha",
            "security check": "security check",
            "just a moment": "challenge page",
            "blocked": "blocked request",
            "please verify": "verification page",
        }

        for marker, reason in markers.items():
            if marker in value:
                return reason

        return None

    def _friendly_browser_error(self, exc: Exception) -> str:
        message = str(exc)
        if "chrome not found" in message.lower():
            return (
                "Chrome not found. Install Chrome/Chromium on the host, or keep "
                "ENABLE_BROWSER_SCRAPER=false to use static scraping only."
            )

        return message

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
            "Referer": "https://in.indeed.com/",
        }
