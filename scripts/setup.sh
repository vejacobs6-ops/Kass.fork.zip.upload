#!/bin/bash
# Auto-setup for KOMMANDRA — AI moved in home og dashboard test 1
set -e

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

echo "== KOMMANDRA auto-setup =="

if ! command -v node >/dev/null 2>&1; then
  echo "ERROR: Node.js 18+ is required."; exit 1
fi
if ! command -v python3 >/dev/null 2>&1; then
  echo "ERROR: Python 3.8+ is required (Korban Local AI server)."; exit 1
fi

chmod +x python_ai_server/*.sh 2>/dev/null || true

if [ ! -f .env.local ]; then
  cp .env.example .env.local
  echo "Created .env.local from .env.example — set JWT_SECRET, REFRESH_SECRET and ADMIN_PASSWORD before production."
fi

echo "Installing dashboard dependencies..."
npm install

echo "Warming up Korban Local AI server..."
bash python_ai_server/startup.sh || echo "WARNING: local AI server did not start — dashboard will fall back to OPENAI_API_KEY."

echo
echo "Setup complete."
echo "  Launch everything : npm run dev   (or bash scripts/start.sh)"
echo "  Reset to fresh    : npm run reset"
