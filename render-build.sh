#!/usr/bin/env bash
set -o errexit

# Install Python dependencies
pip install -r requirements.txt

# Install Chrome for Selenium/SeleniumBase
python -m seleniumbase install chromedriver