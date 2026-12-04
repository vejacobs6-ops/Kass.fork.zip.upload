#!/bin/bash
# Reset KOMMANDRA to a fresh launch-ready state (keeps your .env.local)
set -e

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

echo "== Resetting KOMMANDRA workspace =="

bash python_ai_server/shutdown.sh 2>/dev/null || true

rm -rf node_modules .next .next-dev
rm -f python_ai_server/memory.db python_ai_server/ai_server.log python_ai_server/.ai_server.pid
rm -rf data *.sqlite3 2>/dev/null || true

echo "Clean. Re-running setup..."
bash scripts/setup.sh

echo
echo "Reset complete — ready to launch as new: bash scripts/start.sh"
