from services.scraper.naukri_scraper import NaukriScraper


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
