#!/usr/bin/env bash
set -o errexit

pip install --upgrade pip
pip install -r requirements.txt

# Install Chrome and ChromeDriver for SeleniumBase
python -m seleniumbase install chromedriver

# Run database migrations
alembic upgrade head