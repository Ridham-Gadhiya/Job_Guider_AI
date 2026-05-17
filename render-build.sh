#!/usr/bin/env bash
# exit on error
set -o errexit

# Install Python dependencies
pip install -r requirements.txt

# Download Spacy model
python -m spacy download en_core_web_sm

# Run database migrations on every deploy
alembic upgrade head

