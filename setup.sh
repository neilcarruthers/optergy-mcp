#!/usr/bin/env sh
# Create .venv, install pinned packages, run the offline tests.
set -e
cd "$(dirname "$0")"
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pytest -q
[ -f config.yaml ] || { cp config.example.yaml config.yaml; echo "Created config.yaml - edit it before starting."; }
