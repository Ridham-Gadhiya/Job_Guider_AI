import requests
from bs4 import BeautifulSoup
from services.scraper.base_scraper import BaseScraper


class LinkedInScraper(BaseScraper):
    def scrape(self, url: str) -> dict:
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            )
        }

        response = requests.get(url, headers=headers, timeout=20)

        if response.status_code != 200:
            raise Exception(
                f"Failed to fetch LinkedIn page: HTTP {response.status_code}"
            )

        soup = BeautifulSoup(response.text, "html.parser")

        title = soup.find("h1")
        company = soup.find("a", {"class": "topcard__org-name-link"})
        description = soup.find("div", {"class": "description__text"})

        return {
            "title": title.get_text(strip=True) if title else "No Title",
            "company": company.get_text(strip=True) if company else "No Company",
            "location": None,
            "salary": None,
            "description": (
                description.get_text(separator="\n", strip=True)
                if description
                else ""
            ),
            "source_url": url,
        }
