#!/bin/bash
# Launch the full stack: Korban Local AI server + KOMMANDRA dashboard
set -e

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

if ! pgrep -f "python3 server.py" >/dev/null 2>&1; then
  bash python_ai_server/startup.sh
else
  echo "Korban Local AI server already running."
fi

MODE="${1:-dev}"
if [ "$MODE" = "prod" ]; then
  npm run build
  npm run start
else
  npm run dev
fi
