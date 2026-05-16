from services.scraper.factory import get_scraper

url = "https://www.naukri.com/job-listings-associate-lead-bajaj-finance-limited-pune-0-to-2-years-210426910268?src=drecomm_profile&sid=17770241032996417&xp=1&px=1"

scraper = get_scraper(url)
data = scraper.scrape(url)

print(str(data).encode("utf-8", errors="ignore").decode("utf-8"))   