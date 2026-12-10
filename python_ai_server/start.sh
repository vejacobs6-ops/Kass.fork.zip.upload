#!/usr/bin/env bash
# KOMMANDRA AI - one-command launcher
cd "$(dirname "$0")" || exit 1
mkdir -p data models
if [ ! -f settings.json ]; then
    echo "First run: factory defaults will be created. Open the dashboard to run Vibe Induction."
fi
exec python3 server.py "$@"
