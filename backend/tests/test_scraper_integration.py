import os

import pytest

from services.scraper.indeed_scraper import IndeedScraper


@pytest.mark.skipif(
    os.getenv("RUN_NETWORK_TESTS") != "1",
    reason="Live scraper test is opt-in because it opens a browser and hits Indeed.",
)
def test_indeed_scraper_live_smoke():
    url = "https://in.indeed.com/viewjob?jk=0717596a7411450f"

    data = IndeedScraper().scrape(url)

    assert data["title"]
    assert data["description"] is not None
