from seleniumbase import SB
from bs4 import BeautifulSoup
from services.scraper.base_scraper import BaseScraper


class NaukriScraper(BaseScraper):

    def clean_text(self, text: str) -> str:
        return " ".join(text.split())

    def scrape(self, url: str) -> dict:
        html = ""  # Initialize before block so it's always in scope

        # FIX: Use headless2 (--headless=new) — headless=False breaks on servers
        # FIX: Add incognito and uc=True for better bot-detection bypass
        with SB(uc=True, headless2=True, incognito=True) as sb:
            try:
                sb.uc_open_with_reconnect(url, 4)

                # Wait for React/JS to hydrate page content
                sb.sleep(3)

                # Wait for the job title to appear (proves page rendered)
                try:
                    sb.wait_for_element_present("h1", timeout=12)
                except Exception:
                    pass  # Continue even if h1 doesn't appear

                # Detect bot-block pages
                page_title = sb.get_title().lower()
                if any(k in page_title for k in ("blocked", "security check", "just a moment", "access denied", "robot")):
                    raise Exception(
                        "Naukri blocked the request. "
                        "Try rotating your IP or waiting before retrying."
                    )

                html = sb.get_page_source()

            except Exception as e:
                raise Exception(f"Failed to fetch Naukri page: {e}")

        if not html:
            raise Exception("No HTML retrieved from Naukri page.")

        soup = BeautifulSoup(html, "html.parser")

        # -------------------------
        # TITLE
        # -------------------------
        title = (
            soup.find("h1", {"class": lambda c: c and "title" in c.lower()})
            or soup.find("h1")
        )

        # -------------------------
        # COMPANY
        # FIX: company_tag fallback was shadowing the first find, causing NameError
        # when company_tag is None. Use a clean priority chain.
        # -------------------------
        company_tag = (
            soup.find("a", {"class": "comp-name"})
            or soup.find("a", {"class": lambda c: c and "company" in c.lower()})
            or soup.find("a", title=lambda t: t and "careers" in t.lower())
            or soup.find("span", {"class": lambda c: c and "company" in c.lower()})
            or soup.find("div", {"class": lambda c: c and "company" in c.lower()})
        )

        # -------------------------
        # DESCRIPTION
        # FIX: "dang-inner-html" is Naukri's stable class for description innerHTML
        # FIX: soup.find("div", string=...) only matches divs with direct text —
        #      almost never works for nested HTML. Use .get_text() checks instead.
        # -------------------------
        desc_tag = (
            soup.find("div", {"class": "dang-inner-html"})
            or soup.find("div", {"class": lambda c: c and "description" in c.lower()})
            or soup.find("section", {"class": lambda c: c and "description" in c.lower()})
        )

        # If still not found, grab the largest div by text length as fallback
        if not desc_tag:
            all_divs = soup.find_all("div")
            desc_tag = max(
                (d for d in all_divs if d.get_text(strip=True)),
                key=lambda d: len(d.get_text(strip=True)),
                default=None,
            )

        return {
            "title": title.get_text(strip=True) if title else "No Title",
            "company": company_tag.get_text(strip=True) if company_tag else "No Company",
            "description": self.clean_text(desc_tag.get_text(separator=" ", strip=True)) if desc_tag else "",
            "source_url": url,
        }