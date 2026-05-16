from services.scraper.indeed_scraper import scrape_indeed

url = "https://in.indeed.com/viewjob?jk=0717596a7411450f"

data = scrape_indeed(url)

print(data)