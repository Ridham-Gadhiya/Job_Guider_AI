#!/usr/bin/env bash
set -o errexit

pip install --upgrade pip
pip install -r requirements.txt

if [ "${ENABLE_BROWSER_SCRAPER:-false}" = "true" ] || [ "${ENABLE_BROWSER_SCRAPER:-false}" = "True" ]; then
  echo "Installing Chrome for Testing and ChromeDriver for browser scraping..."
  python -m seleniumbase get cft stable
  python -m seleniumbase get chromedriver stable
else
  echo "Skipping browser install because ENABLE_BROWSER_SCRAPER is not true."
fi

alembic upgrade head
