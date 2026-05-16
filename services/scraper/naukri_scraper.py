# from seleniumbase import SB
# from bs4 import BeautifulSoup
# from services.scraper.base_scraper import BaseScraper


# class NaukriScraper(BaseScraper):

#     def clean_text(self, text):
#         return " ".join(text.split())

#     def scrape(self, url: str) -> dict:

#         with SB(uc=True, headless=False) as sb:
#             sb.open(url)

#             # 🔥 WAIT FOR REAL CONTENT
#             sb.wait_for_element("h1", timeout=15)

#             html = sb.get_page_source()

#         soup = BeautifulSoup(html, "html.parser")

#         # -------------------------
#         # TITLE
#         # -------------------------
#         title = soup.find("h1")

#         # -------------------------
#         # COMPANY
#         # -------------------------
#         company = soup.find("a", {"class": "comp-name"}) \
#             or soup.find("span", {"class": "styles_company__name__"})
#         company_tag = soup.find("a", title=lambda t: t and t.endswith("Careers"))
#         company = company_tag.text.strip() if company_tag else "No Company"

#         # -------------------------
#         # DESCRIPTION (IMPORTANT)
#         # -------------------------
#         desc_tag = soup.find("div", {"class": "dang-inner-html"}) \
#             or soup.find("section") \
#             or soup.find("div", string=lambda x: x and len(x) > 200)

#         description = self.clean_text(desc_tag.text) if desc_tag else "No Description"

#         return {
#             "title": title.text.strip() if title else "No Title",
#             "company": company_tag.text.strip() if company else "No Company",
#             "description": description,
#             "source_url": url
#         }

class NaukriScraper:
    def scrape(self, url: str):
        raise NotImplementedError(
            "Naukri scraper temporarily disabled in production."
        )