# from seleniumbase import SB
# from bs4 import BeautifulSoup
# from services.scraper.base_scraper import BaseScraper
# import time

# class IndeedScraper(BaseScraper):
#     def scrape(self, url: str) -> dict:
#         # Use SeleniumBase with Undetected-Chromedriver mode (uc=True) to bypass Cloudflare for Free
#         with SB(uc=True, headless=True, incognito=True) as sb:
#             try:
#                 # Navigating to the URL bypasses Cloudflare automatically usually
#                 sb.uc_open_with_reconnect(url, 4)
                
#                 # Check for Cloudflare block just in case
#                 if "blocked" in sb.get_title().lower() or "security check" in sb.get_title().lower():
#                     raise Exception("Access Denied: Indeed blocked the request via Cloudflare despite UC mode. Sometimes Cloudflare flags your IP, requiring you to use non-headless mode or wait.")

#                 # Get page source after Javascript executes
#                 html = sb.get_page_source()
#             except Exception as e:
#                 raise Exception(f"Failed to fetch Indeed page natively: {e}")

#         # Use BeautifulSoup to parse the rendered HTML
#         soup = BeautifulSoup(html, "html.parser")
        
#         # Selectors for Indeed (These change frequently)
#         title = soup.find("h1") or soup.find("h2", {"class": "jobsearch-JobInfoHeader-title"})
#         company = soup.find("div", {"data-company-name": "true"}) or soup.find("a", {"class": "css-11s325y e1wnkr790"})
#         description = soup.find("div", {"id": "jobDescriptionText"})

#         return {
#             "title": title.text.strip() if title else "No Title",
#             "company": company.text.strip() if company else "No Company",
#             "description": description.text.strip() if description else ""
#         }

class IndeedScraper:
    def scrape(self, url: str):
        raise NotImplementedError(
            "Indeed scraper temporarily disabled in production."
        )