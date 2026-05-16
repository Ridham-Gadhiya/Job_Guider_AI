# import requests
# from bs4 import BeautifulSoup
# from services.scraper.base_scraper import BaseScraper

# class LinkedInScraper(BaseScraper):

#     def scrape(self, url: str) -> dict:
#         headers = {
#             "User-Agent": "Mozilla/5.0"
#         }

#         response = requests.get(url, headers=headers)

#         if response.status_code != 200:
#             raise Exception("Failed to fetch LinkedIn page")

#         soup = BeautifulSoup(response.text, "html.parser")

#         # NOTE: LinkedIn blocks scraping — this is basic version
#         title = soup.find("h1")
#         company = soup.find("a", {"class": "topcard__org-name-link"})
#         description = soup.find("div", {"class": "description__text"})

#         response = requests.get(
#             url,
#             headers={"User-Agent": "Mozilla/5.0"},
#             timeout=10
#         )

#         return {
#             "title": title.text.strip() if title else None,
#             "company": company.text.strip() if company else None,
#             "location": None,
#             "salary": None,
#             "description": description.text.strip() if description else None,
#             "source_url": url
#         }

class LinkedInScraper:
    def scrape(self, url: str):
        raise NotImplementedError(
            "LinkedIn scraper temporarily disabled in production."
        )