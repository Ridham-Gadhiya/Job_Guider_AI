import requests
from bs4 import BeautifulSoup
from services.scraper.base_scraper import BaseScraper


class NaukriScraper(BaseScraper):
    def scrape(self, url: str) -> dict:
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            ),
            "Accept-Language": "en-US,en;q=0.9",
        }

        response = requests.get(url, headers=headers, timeout=20)

        if response.status_code != 200:
            raise Exception(
                f"Naukri returned status code {response.status_code}"
            )

        soup = BeautifulSoup(response.text, "html.parser")

        # Title
        title_tag = (
            soup.find("h1", class_="styles_jd-header-title__rZwM1")
            or soup.find("h1")
        )

        # Company
        company_tag = (
            soup.find("a", class_="comp-name")
            or soup.find("span", class_="styles_jd-header-comp-name__MvqAI")
        )

        # Description
        description_tag = (
            soup.find("div", class_="dang-inner-html")
            or soup.find("section")
        )

        if not title_tag and not description_tag:
            raise Exception(
                "Could not extract job data. Naukri may have blocked the request."
            )

        return {
            "title": (
                title_tag.get_text(strip=True)
                if title_tag else "No Title"
            ),
            "company": (
                company_tag.get_text(strip=True)
                if company_tag else "No Company"
            ),
            "description": (
                description_tag.get_text(separator="\n", strip=True)
                if description_tag else "No Description"
            ),
            "source_url": url,
        }