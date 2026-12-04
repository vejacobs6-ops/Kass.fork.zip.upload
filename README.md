# KOMMANDRA — AI moved in home og dashboard test 1

🤖 **Executive AI Profit Ops Suite — powered by our own sovereign local AI**

The original KOMMANDRA dashboard (design, branding, UI/UX, and every feature intact) with the AI engine moved in-house: the primary brain is now the **Korban Local AI server** (`python_ai_server/`) — 100% local, zero third-party dependencies, zero data leakage, zero Google/tracking. OpenAI GPT-4o remains an optional fallback engine.

## 🧠 AI Architecture

```
Dashboard (Next.js 15) ──> /api/agents/* ──> Korban Local AI (http://127.0.0.1:8000)
                                  │
                                  └─ fallback: OpenAI GPT-4o (OPENAI_API_KEY, optional)

Direct local AI surface: /api/ai/local (chat · memory · health · stats)
```

- **Primary**: Korban Local AI — persistent SQLite memory, project-scoped context, k-NN + Markov learning. Runs offline.
- **Fallback**: OpenAI GPT-4o, used only when explicitly preferred or when the local server is down.
- **Removed**: `@google/genai` / Gemini, Google Search grounding, Google Fonts (fonts are now self-hosted), same.dev builder runtime, Unsplash/same-assets remote image hosts.

## 🚀 Quick Start (auto setup)

```bash
bash scripts/setup.sh     # installs deps, creates .env.local, boots the Korban AI server
bash scripts/start.sh     # launches AI server + dashboard (dev)
bash scripts/start.sh prod
npm run reset             # wipe everything and re-setup, ready to launch as new
```

Manual alternative:

```bash
npm install
cp .env.example .env.local
npm run ai:start
npm run dev
```

Open [http://localhost:3000](http://localhost:3000) — default login `admin` / `admin123` (set `ADMIN_PASSWORD` in `.env.local` before any real use).

## 📡 Local AI Server

Zero-dependency Python HTTP API in `python_ai_server/`:

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/ai/health` | Health check |
| GET | `/ai/stats` | Memory/learning statistics |
| POST | `/ai/chat` | Chat with the AI (`{query, project}`) |
| POST | `/ai/memory` | Save a memory |
| POST | `/ai/conversation` | Conversation history |

Manage it with `npm run ai:start` / `ai:stop` / `ai:status`. Drop a `.gguf` model file to upgrade the brain (auto-detected) — see `python_ai_server/README.md`.

## 📚 Docs

- [SETUP.md](SETUP.md) — full environment variable reference
- [DEPLOYMENT.md](DEPLOYMENT.md) — deployment notes
- [python_ai_server/README.md](python_ai_server/README.md) — local AI server details

## 📄 License

MIT — see [LICENSE](LICENSE).
