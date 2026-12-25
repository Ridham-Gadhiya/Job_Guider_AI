from app.core.url_safety import extract_source_from_url, validate_scraper_url
from services.scraper.indeed_scraper import IndeedScraper
from services.scraper.linkedin_scraper import LinkedInScraper
from services.scraper.naukri_scraper import NaukriScraper


def get_scraper(url: str):
    validated = validate_scraper_url(url)
    source = extract_source_from_url(validated)

    if source == "LinkedIn":
        return LinkedInScraper()
    if source == "Indeed":
        return IndeedScraper()
    if source == "Naukri":
        return NaukriScraper()
    raise ValueError("No scraper available for this URL")
