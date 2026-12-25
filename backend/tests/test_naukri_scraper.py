import pytest

from services.scraper.naukri_scraper import NaukriScraper, NaukriScraperError


def test_parse_naukri_jobposting_json_ld():
    html = """
    <html>
      <head>
        <script type="application/ld+json">
          {
            "@context": "https://schema.org",
            "@type": "JobPosting",
            "title": "Python Developer",
            "description": "<p>Build APIs with FastAPI and PostgreSQL.</p>",
            "hiringOrganization": {"@type": "Organization", "name": "Acme Tech"},
            "jobLocation": {
              "@type": "Place",
              "address": {
                "@type": "PostalAddress",
                "addressLocality": "Bengaluru",
                "addressRegion": "Karnataka",
                "addressCountry": "IN"
              }
            },
            "baseSalary": {
              "@type": "MonetaryAmount",
              "currency": "INR",
              "value": {
                "@type": "QuantitativeValue",
                "minValue": 600000,
                "maxValue": 1200000,
                "unitText": "YEAR"
              }
            }
          }
        </script>
      </head>
    </html>
    """

    data = NaukriScraper()._parse_html(html, "https://www.naukri.com/job-listings-demo")

    assert data["title"] == "Python Developer"
    assert data["company"] == "Acme Tech"
    assert data["description"] == "Build APIs with FastAPI and PostgreSQL."
    assert data["location"] == "Bengaluru, Karnataka, IN"
    assert data["salary"] == "INR 600000 - 1200000 YEAR"


def test_parse_naukri_falls_back_to_visible_markup():
    html = """
    <html>
      <body>
        <h1 class="styles_jd-header-title__abc">Data Analyst</h1>
        <a class="comp-name">Example Analytics</a>
        <span class="location">Pune</span>
        <div class="dang-inner-html">
          SQL dashboards
          <br>
          Python reporting
        </div>
      </body>
    </html>
    """

    data = NaukriScraper()._parse_html(html, "https://www.naukri.com/job-listings-demo")

    assert data["title"] == "Data Analyst"
    assert data["company"] == "Example Analytics"
    assert data["location"] == "Pune"
    assert "SQL dashboards" in data["description"]
    assert "Python reporting" in data["description"]


def test_parse_naukri_uses_meta_tags_when_visible_markup_is_missing():
    html = """
    <html>
      <head>
        <meta property="og:title" content="Backend Developer at Widget Labs">
        <meta name="description" content="Work on Django APIs and cloud services.">
      </head>
    </html>
    """

    data = NaukriScraper()._parse_html(html, "https://www.naukri.com/job-listings-demo")

    assert data["title"] == "Backend Developer at Widget Labs"
    assert data["description"] == "Work on Django APIs and cloud services."


def test_naukri_requires_title_or_description_for_success():
    data = {
        "title": "No Title",
        "company": "Only Company Found",
        "description": "",
    }

    assert NaukriScraper()._has_usable_data(data) is False


def test_naukri_reports_anti_bot_page_exactly(monkeypatch):
    scraper = NaukriScraper()
    monkeypatch.setenv("ENABLE_BROWSER_SCRAPER", "true")

    def blocked_fetch(_url):
        raise NaukriScraperError(
            "Naukri served an anti-bot/login page during static fetch (captcha)."
        )

    def blocked_browser(_url):
        raise NaukriScraperError(
            "Naukri served an anti-bot/login page during browser fetch (security check)."
        )

    monkeypatch.setattr(scraper, "_fetch_html", blocked_fetch)
    monkeypatch.setattr(scraper, "_fetch_html_with_browser", blocked_browser)

    with pytest.raises(NaukriScraperError) as exc:
        scraper.scrape("https://www.naukri.com/job-listings-demo")

    message = str(exc.value)
    assert "static fetch" in message
    assert "captcha" in message
    assert "browser fetch" in message
    assert "security check" in message


def test_naukri_browser_fallback_is_disabled_by_default(monkeypatch):
    scraper = NaukriScraper()
    monkeypatch.delenv("ENABLE_BROWSER_SCRAPER", raising=False)

    def blocked_fetch(_url):
        raise NaukriScraperError(
            "Naukri served an anti-bot/login page during static fetch (captcha)."
        )

    def browser_should_not_run(_url):
        raise AssertionError("browser fallback should be opt-in")

    monkeypatch.setattr(scraper, "_fetch_html", blocked_fetch)
    monkeypatch.setattr(scraper, "_fetch_html_with_browser", browser_should_not_run)

    with pytest.raises(NaukriScraperError) as exc:
        scraper.scrape("https://www.naukri.com/job-listings-demo")

    message = str(exc.value)
    assert "captcha" in message
    assert "browser fetch: disabled" in message
