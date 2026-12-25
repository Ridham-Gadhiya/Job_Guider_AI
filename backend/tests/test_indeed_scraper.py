import pytest

from services.scraper.indeed_scraper import IndeedScraper, IndeedScraperError


def test_parse_indeed_visible_markup():
    html = """
    <html>
      <body>
        <h1 data-testid="simpleHeader">Python Developer</h1>
        <div data-testid="inlineHeader-companyName">Acme Tech</div>
        <div id="jobDescriptionText">
          Build APIs with FastAPI.
        </div>
      </body>
    </html>
    """

    data = IndeedScraper()._parse_html(html)

    assert data["title"] == "Python Developer"
    assert data["company"] == "Acme Tech"
    assert data["description"] == "Build APIs with FastAPI."


def test_indeed_browser_fallback_is_disabled_by_default(monkeypatch):
    scraper = IndeedScraper()
    monkeypatch.setenv("ENABLE_BROWSER_SCRAPER", "false")

    def blocked_fetch(_url):
        raise IndeedScraperError(
            "Indeed served an anti-bot page during static fetch (captcha)."
        )

    def browser_should_not_run(_url):
        raise AssertionError("browser fallback should be opt-in")

    monkeypatch.setattr(scraper, "_fetch_html", blocked_fetch)
    monkeypatch.setattr(scraper, "_fetch_html_with_browser", browser_should_not_run)

    with pytest.raises(IndeedScraperError) as exc:
        scraper.scrape("https://in.indeed.com/viewjob?jk=demo")

    message = str(exc.value)
    assert "captcha" in message
    assert "browser fetch: disabled" in message


def test_indeed_browser_fallback_auto_uses_detected_chrome(monkeypatch):
    scraper = IndeedScraper()
    monkeypatch.delenv("ENABLE_BROWSER_SCRAPER", raising=False)
    monkeypatch.setattr(scraper, "_has_usable_browser", lambda: True)

    assert scraper._browser_fallback_enabled() is True


def test_indeed_browser_fallback_auto_skips_missing_chrome(monkeypatch):
    scraper = IndeedScraper()
    monkeypatch.delenv("ENABLE_BROWSER_SCRAPER", raising=False)
    monkeypatch.setattr(scraper, "_has_usable_browser", lambda: False)

    assert scraper._browser_fallback_enabled() is False


def test_indeed_reports_missing_chrome_clearly(monkeypatch):
    scraper = IndeedScraper()
    monkeypatch.setenv("ENABLE_BROWSER_SCRAPER", "true")

    def empty_fetch(_url):
        return "<html><body>No job content</body></html>"

    def missing_chrome(_url):
        raise Exception("Chrome not found! Install it first!")

    monkeypatch.setattr(scraper, "_fetch_html", empty_fetch)
    monkeypatch.setattr(scraper, "_fetch_html_with_browser", missing_chrome)

    with pytest.raises(IndeedScraperError) as exc:
        scraper.scrape("https://in.indeed.com/viewjob?jk=demo")

    message = str(exc.value)
    assert "Chrome not found" in message
    assert "ENABLE_BROWSER_SCRAPER=false" in message


def test_indeed_reports_http_403_as_static_block(monkeypatch):
    class Response:
        status_code = 403
        text = ""

    scraper = IndeedScraper()
    monkeypatch.setattr(
        "services.scraper.indeed_scraper.cloudscraper.create_scraper",
        lambda: type("Scraper", (), {"get": lambda *_args, **_kwargs: Response()})(),
    )

    with pytest.raises(IndeedScraperError) as exc:
        scraper._fetch_html("https://in.indeed.com/viewjob?jk=demo")

    assert "blocked static scraping with HTTP 403" in str(exc.value)
