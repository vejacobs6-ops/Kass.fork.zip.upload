# KOMMANDRA AI — Local Python Agent + Dashboard

A fully local AI agent: real `.gguf` inference via `llama-cpp-python`, a built-in
learning brain (k-NN memory, Markov chains, feedback reinforcement), and the
KOMMANDRA web dashboard served by the server itself. **100% local, zero external
calls, no accounts, no telemetry.**

## Quick start

```bash
cd python_ai_server
chmod +x start.sh
./start.sh                 # or: python3 server.py [--host 127.0.0.1] [--port 8000]
```

Open **http://127.0.0.1:8000** — first run launches **Vibe Induction**, the
first-use wizard: name your agent, pick its vibe, write your own system prompt,
(optionally) upload a `.gguf` model, done. Everything can be changed later.

## Optional: real GGUF inference

```bash
pip install llama-cpp-python
```

Without it, KOMMANDRA runs its built-in learning brain. With it, drop any
`.gguf` model into the **Models** tab (drag & drop or click), hit **Activate**,
and the agent thinks with that model — memory context from past chats is
injected into the prompt automatically.

## What's inside

| File | Purpose |
|---|---|
| `server.py` | Stdlib-only HTTP server + JSON API (serves the dashboard) |
| `engine.py` | GGUF inference, memory, learning, feedback, export, factory reset |
| `config.py` | Factory defaults + `settings.json` persistence (never wipes unknown keys) |
| `dashboard.html` | KOMMANDRA UI: Chat, Models, Memory, Stats, Settings, wizard |
| `start.sh` | One-command launcher |

Runtime data (git-ignored): `settings.json`, `data/kommandra.db`, `models/*.gguf`.

## API

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Dashboard |
| GET | `/api/health` | Status + backend in use |
| GET | `/api/stats` | Memories, conversations, feedback, learning score |
| GET/POST | `/api/settings` | Read / patch full settings |
| POST | `/api/factory-reset` | Wipe to defaults (`keep_models`, `keep_settings` flags) |
| GET | `/api/models` | List models + llama.cpp status |
| POST | `/api/models/upload?filename=x.gguf` | Raw-body model upload |
| POST | `/api/models/activate` | Switch active model |
| POST | `/api/models/delete` | Remove a model |
| POST | `/api/chat` | `{message, project, session_id, history}` → reply |
| POST | `/api/feedback` | 👍/👎 reinforces or down-weights memories |
| GET | `/api/memories` / `/api/conversations` | Inspect what it learned |
| POST | `/api/memories/delete` · `/clear` | Forget specific or all memories |
| GET/POST | `/api/projects` (+ `/create`, `/delete`) | Separate context per project |
| GET | `/api/export` | Download everything as JSON |

## Customisation

Everything lives in **Settings** in the dashboard (or `settings.json`):

- **Agent** — name, tagline, vibe (helpful / concise / creative / technical /
  casual / custom), full custom system prompt, emojis on/off
- **Model** — context size, threads, GPU layers, batch, temperature, top-p,
  top-k, repeat penalty, max tokens, stop sequences, verbose logs
- **Learning** — master switch, auto-learn, k-NN (k, threshold, prompt
  injection count), Markov (order, depth), reinforcement (👍/👎 weights,
  auto-forget threshold, memory cap)
- **Server** — host/port; **UI** — accent colour, default project

## Privacy

Zero Trust • Zero Leakage • 100% Local. No third-party APIs, no internet
calls, all data in this folder. `GET /api/export` proves it — take your data
anytime.
