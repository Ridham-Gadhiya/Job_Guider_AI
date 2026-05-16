from services.scraper.linkedin_scraper import LinkedInScraper
from services.scraper.indeed_scraper import IndeedScraper
from services.scraper.naukri_scraper import NaukriScraper


def get_scraper(url: str):
    if "linkedin.com" in url:
        return LinkedInScraper()
    elif "indeed.com" in url:
        return IndeedScraper()
    elif "naukri.com" in url:
        return NaukriScraper()
    else:
        raise Exception("No scraper available for this URL")