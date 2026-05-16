#!/usr/bin/env bash
# exit on error
set -o errexit

pip install -r requirements.txt

# Download Spacy model
python -m spacy download en_core_web_sm

# Add any other build steps here (like database migrations)
# alembic upgrade head
