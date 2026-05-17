from seleniumbase import SB
from bs4 import BeautifulSoup
from services.scraper.base_scraper import BaseScraper


class IndeedScraper(BaseScraper):
    def scrape(self, url: str) -> dict:
        html = ""  # FIX #2: initialize before try/with block

        # FIX #1: Use headless2 instead of headless — far less detectable by Cloudflare
        with SB(uc=True, headless2=True, incognito=True) as sb:
            try:
                sb.uc_open_with_reconnect(url, 4)

                # FIX #4: Wait for React to finish rendering job content
                sb.sleep(3)

                # Try to wait for the description div to appear
                try:
                    sb.wait_for_element_present(
                        'div[id="jobDescriptionText"]', timeout=10
                    )
                except Exception:
                    pass  # Element may not exist on all pages, proceed anyway

                # Check for Cloudflare block
                title_lower = sb.get_title().lower()
                if "blocked" in title_lower or "security check" in title_lower or "just a moment" in title_lower:
                    raise Exception(
                        "Access Denied: Cloudflare blocked the request. "
                        "Try using headless=False, a residential proxy, or wait before retrying."
                    )

                html = sb.get_page_source()

            except Exception as e:
                raise Exception(f"Failed to fetch Indeed page: {e}")

        if not html:
            raise Exception("No HTML retrieved from Indeed page.")

        # Parse the fully-rendered HTML
        soup = BeautifulSoup(html, "html.parser")

        # FIX #3: Use more robust selectors + data-testid attributes
        # Title
        title = (
            soup.find("h1", {"data-testid": "simpleHeader"})         # newer Indeed
            or soup.find("h1", {"class": lambda c: c and "jobsearch" in c})
            or soup.find("h1")
        )

        # Company — use data-testid which is more stable than random CSS classes
        company = (
            soup.find("div", {"data-testid": "inlineHeader-companyName"})
            or soup.find("div", {"data-company-name": True})
            or soup.find("a", {"data-testid": "company-name"})
        )

        # Description — id is still most reliable, but fall back to class patterns
        description = (
            soup.find("div", {"id": "jobDescriptionText"})
            or soup.find("div", {"class": lambda c: c and "jobDescription" in c})
        )

        return {
            "title": title.get_text(strip=True) if title else "No Title",
            "company": company.get_text(strip=True) if company else "No Company",
            "description": description.get_text(separator="\n", strip=True) if description else "",
        }
