#!/usr/bin/env bash
set -o errexit

pip install --upgrade pip
pip install -r requirements.txt

# Install Chrome/Chromedriver
python -m seleniumbase install chromedriver

# Run all database migrations
alembic upgrade head