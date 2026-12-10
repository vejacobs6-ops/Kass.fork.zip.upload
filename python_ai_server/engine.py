"""KOMMANDRA AI - engine.

Real GGUF inference via llama-cpp-python when available, with a fully local
fallback brain (TF-IDF k-NN memory, Markov chains, reinforcement learning from
feedback). No data ever leaves the machine.
"""
import hashlib
import json
import math
import os
import random
import re
import sqlite3
import threading
import time
from collections import defaultdict

import config

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
MODELS_DIR = os.path.join(BASE_DIR, "models")
DB_PATH = os.path.join(DATA_DIR, "kommandra.db")

try:
    import llama_cpp
    LLAMA_CPP_AVAILABLE = True
except ImportError:
    llama_cpp = None
    LLAMA_CPP_AVAILABLE = False

_WORD_RE = re.compile(r"[a-z0-9']+")
STOP_WORDS = {
    "the", "a", "an", "and", "or", "but", "if", "of", "to", "in", "on", "at",
    "is", "are", "was", "were", "be", "been", "it", "its", "this", "that",
    "these", "those", "i", "you", "he", "she", "we", "they", "my", "your",
    "me", "him", "her", "us", "them", "do", "does", "did", "so", "as", "for",
    "with", "by", "from", "not", "no", "yes"
}

STYLES = {
    "helpful": "You are {name}, a helpful, clear and friendly local AI assistant.",
    "concise": "You are {name}. Answer in the fewest words that fully solve the request.",
    "creative": "You are {name}, an imaginative assistant who offers vivid ideas and fresh angles.",
    "technical": "You are {name}, a precise technical assistant. Prefer exact, structured answers.",
    "casual": "You are {name}, a relaxed, friendly chat companion. Keep it natural and light.",
    "custom": "{extra}"
}


def tokenize(text):
    return [w for w in _WORD_RE.findall((text or "").lower()) if w not in STOP_WORDS]


class Engine:
    def __init__(self, settings=None):
        os.makedirs(DATA_DIR, exist_ok=True)
        os.makedirs(MODELS_DIR, exist_ok=True)
        self.settings = settings or config.load_settings()
        self.db = sqlite3.connect(DB_PATH, check_same_thread=False)
        self.db.execute("PRAGMA journal_mode=WAL")
        self._db_lock = threading.Lock()
        self._model_lock = threading.Lock()
        self._llm = None
        self._llm_key = None
        self._init_db()
        self.rebuild_learning()

    # ------------------------------------------------------------------ DB
    def _init_db(self):
        with self._db_lock:
            self.db.executescript("""
            CREATE TABLE IF NOT EXISTS conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user TEXT NOT NULL,
                ai TEXT NOT NULL,
                project TEXT,
                session_id TEXT,
                source TEXT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS memories (
                id TEXT PRIMARY KEY,
                query TEXT NOT NULL,
                response TEXT NOT NULL,
                project TEXT,
                weight REAL DEFAULT 1.0,
                uses INTEGER DEFAULT 0,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS feedback (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                message_key TEXT NOT NULL,
                kind TEXT NOT NULL,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS projects (
                name TEXT PRIMARY KEY,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            );
            """)
            self.db.execute(
                "INSERT OR IGNORE INTO projects (name) VALUES (?)",
                (self.settings.get("ui", {}).get("default_project", "default"),)
            )
            self.db.commit()

    def close(self):
        with self._db_lock:
            self.db.close()

    # ------------------------------------------------------------- learning
    def rebuild_learning(self):
        learn = self.settings.get("learning", {})
        self.knn = []
        self.markov = defaultdict(list)
        order = max(1, int(learn.get("markov_order", 2)))
        self._markov_order = order
        with self._db_lock:
            rows = self.db.execute(
                "SELECT id, query, response, project, weight FROM memories"
            ).fetchall()
        for mid, query, response, project, weight in rows:
            self.knn.append({"id": mid, "query": query, "response": response,
                             "project": project, "weight": float(weight)})
            words = tokenize(query)
            for i in range(len(words) - order):
                context = " ".join(words[i:i + order])
                self.markov[context].append(words[i + order])

    def save_memory(self, query, response, project=None):
        learn = self.settings.get("learning", {})
        max_mem = int(learn.get("max_memories", 5000))
        mid = "mem-" + hashlib.md5(
            f"{query}|{response}|{time.time()}".encode()).hexdigest()[:16]
        with self._db_lock:
            self.db.execute(
                "INSERT OR REPLACE INTO memories (id, query, response, project) VALUES (?,?,?,?)",
                (mid, query, response, project))
            self.db.commit()
        self.knn.append({"id": mid, "query": query, "response": response,
                         "project": project, "weight": 1.0})
        order = self._markov_order
        words = tokenize(query)
        for i in range(len(words) - order):
            context = " ".join(words[i:i + order])
            self.markov[context].append(words[i + order])
        if max_mem > 0 and len(self.knn) > max_mem:
            self.knn.sort(key=lambda m: m["weight"], reverse=True)
            dropped = self.knn[max_mem:]
            self.knn = self.knn[:max_mem]
            with self._db_lock:
                for m in dropped:
                    self.db.execute("DELETE FROM memories WHERE id = ?", (m["id"],))
                self.db.commit()
        return mid

    def save_conversation(self, user_msg, ai_msg, project=None, session_id=None, source=None):
        with self._db_lock:
            self.db.execute(
                "INSERT INTO conversations (user, ai, project, session_id, source) VALUES (?,?,?,?,?)",
                (user_msg, ai_msg, project, session_id, source))
            self.db.commit()

    def find_similar(self, query, k=5, threshold=0.0, project=None):
        q_words = set(tokenize(query))
        if not q_words:
            return []
        scored = []
        for mem in self.knn:
            if project and mem.get("project") and mem["project"] != project:
                continue
            m_words = set(tokenize(mem["query"]))
            if not m_words:
                continue
            overlap = len(q_words & m_words)
            if overlap == 0:
                continue
            score = (overlap / math.sqrt(len(q_words) * len(m_words))) * max(mem["weight"], 0.01)
            if score >= threshold:
                scored.append((score, mem))
        scored.sort(key=lambda pair: pair[0], reverse=True)
        return scored[:k]

    def markov_generate(self, query):
        words = tokenize(query)
        if len(words) < self._markov_order:
            return ""
        for start in range(len(words) - self._markov_order, -1, -1):
            context = " ".join(words[start:start + self._markov_order])
            if context in self.markov:
                out = list(words[start:])
                for _ in range(int(self.settings["learning"].get("markov_max_words", 40))):
                    nxt = random.choice(self.markov[context])
                    out.append(nxt)
                    context = " ".join(out[-self._markov_order:])
                return " ".join(out)
        return ""

    def apply_feedback(self, message_key, kind):
        learn = self.settings.get("learning", {})
        good = float(learn.get("good_weight", 1.0))
        bad = float(learn.get("bad_weight", 0.5))
        forget = float(learn.get("forget_below", 0.1))
        delta = good if kind == "good" else -bad
        with self._db_lock:
            self.db.execute(
                "INSERT INTO feedback (message_key, kind) VALUES (?,?)",
                (message_key, kind))
        changed = []
        forgotten = 0
        for mem in self.knn:
            if message_key in mem["response"][:120] or message_key in mem["id"]:
                mem["weight"] = round(mem["weight"] + delta, 3)
                changed.append(mem)
        with self._db_lock:
            for mem in changed:
                if mem["weight"] < forget:
                    self.db.execute("DELETE FROM memories WHERE id = ?", (mem["id"],))
                else:
                    self.db.execute("UPDATE memories SET weight = ? WHERE id = ?",
                                    (mem["weight"], mem["id"]))
            self.db.commit()
        if changed:
            kept = [m for m in self.knn if m["weight"] >= forget]
            forgotten = len(self.knn) - len(kept)
            self.knn = kept
        return {"updated": len(changed), "forgotten": forgotten}

    # ------------------------------------------------------------ GGUF model
    def list_models(self):
        models = []
        if os.path.isdir(MODELS_DIR):
            for name in sorted(os.listdir(MODELS_DIR)):
                path = os.path.join(MODELS_DIR, name)
                if os.path.isfile(path) and name.lower().endswith(".gguf"):
                    models.append({
                        "name": name,
                        "size_bytes": os.path.getsize(path),
                        "size_mb": round(os.path.getsize(path) / (1024 * 1024), 1),
                        "active": name == self.settings.get("model", {}).get("active"),
                    })
        return models

    def save_model_upload(self, filename, data):
        safe = os.path.basename(filename or "").strip()
        if not safe.lower().endswith(".gguf"):
            raise ValueError("Only .gguf files are supported")
        if not safe or safe in (".", ".."):
            raise ValueError("Invalid filename")
        path = os.path.join(MODELS_DIR, safe)
        with open(path, "wb") as fh:
            fh.write(data)
        return {"name": safe, "size_bytes": len(data)}

    def delete_model(self, name):
        safe = os.path.basename(name)
        path = os.path.join(MODELS_DIR, safe)
        if os.path.exists(path):
            os.remove(path)
        if self.settings.get("model", {}).get("active") == safe:
            self.settings["model"]["active"] = None
            config.save_settings(self.settings)
            self.reload_model()
        return {"deleted": safe}

    def activate_model(self, name):
        models = {m["name"] for m in self.list_models()}
        safe = os.path.basename(name or "")
        if safe and safe not in models:
            raise ValueError(f"Model not found: {safe}")
        self.settings.setdefault("model", {})["active"] = safe or None
        config.save_settings(self.settings)
        self.reload_model()
        return self.model_status()

    def reload_model(self):
        with self._model_lock:
            if self._llm is not None:
                del self._llm
                self._llm = None
                self._llm_key = None

    def _get_llm(self):
        if not LLAMA_CPP_AVAILABLE:
            return None
        model_cfg = self.settings.get("model", {})
        active = model_cfg.get("active")
        if not active:
            return None
        path = os.path.join(MODELS_DIR, os.path.basename(active))
        if not os.path.exists(path):
            return None
        key = (active, model_cfg.get("n_ctx"), model_cfg.get("n_threads"),
               model_cfg.get("n_gpu_layers"), model_cfg.get("n_batch"),
               model_cfg.get("verbose"))
        if self._llm is not None and self._llm_key == key:
            return self._llm
        with self._model_lock:
            if self._llm is not None and self._llm_key == key:
                return self._llm
            kwargs = {
                "model_path": path,
                "n_ctx": int(model_cfg.get("n_ctx", 4096)),
                "n_threads": int(model_cfg.get("n_threads", 0)) or None,
                "n_batch": int(model_cfg.get("n_batch", 512)),
                "verbose": bool(model_cfg.get("verbose", False)),
            }
            n_gpu = model_cfg.get("n_gpu_layers", -1)
            if n_gpu is not None and int(n_gpu) != -1:
                kwargs["n_gpu_layers"] = int(n_gpu)
            self._llm = llama_cpp.Llama(**kwargs)
            self._llm_key = key
            return self._llm

    def model_status(self):
        model_cfg = self.settings.get("model", {})
        return {
            "llama_cpp_installed": LLAMA_CPP_AVAILABLE,
            "active_model": model_cfg.get("active"),
            "model_loaded": self._llm is not None,
            "models_dir": MODELS_DIR,
            "backend_in_use": self._active_backend(),
        }

    def _active_backend(self):
        if LLAMA_CPP_AVAILABLE and self.settings.get("model", {}).get("active"):
            return "gguf"
        return "local-learning"

    # ------------------------------------------------------------ generation
    def _build_system_prompt(self):
        agent = self.settings.get("agent", {})
        style = agent.get("style", "helpful")
        template = STYLES.get(style, STYLES["helpful"])
        prompt = template.format(name=agent.get("name", "KOMMANDRA"),
                                 extra=agent.get("system_prompt", ""))
        if agent.get("system_prompt") and style != "custom":
            prompt += "\n" + agent["system_prompt"]
        return prompt.strip()

    def _fallback_response(self, query, project=None):
        learn = self.settings.get("learning", {})
        if learn.get("knn_enabled", True):
            hits = self.find_similar(
                query, k=1,
                threshold=float(learn.get("knn_threshold", 0.30)),
                project=project)
            if hits:
                hit = hits[0][1]
                with self._db_lock:
                    self.db.execute(
                        "UPDATE memories SET uses = uses + 1 WHERE id = ?", (hit["id"],))
                    self.db.commit()
                return hit["response"], "memory-knn"
        if learn.get("markov_enabled", True):
            gen = self.markov_generate(query)
            if gen and len(gen) > len(query) * 0.5:
                return gen, "memory-markov"
        return self._default_reply(query), "fallback"

    def _default_reply(self, query):
        agent = self.settings.get("agent", {})
        name = agent.get("name", "KOMMANDRA")
        q = (query or "").lower()
        memories = len(self.knn)
        if not q.strip():
            return f"I'm {name}. Say something and I'll learn from it."
        if re.search(r"\b(hi|hello|hey|yo|greetings)\b", q):
            return (f"Hey! I'm {name}, running fully local on your machine. "
                    f"What should we dig into?")
        if "thank" in q:
            return "Anytime. What's next?"
        if "your name" in q or "who are you" in q:
            return (f"I'm {name} — a private, local AI agent. I learn from our "
                    f"conversations and nothing ever leaves this machine.")
        if "what can you do" in q or "help" in q or "capabilities" in q:
            return (
                f"I'm {name}. Here's what I do:\n"
                "- Chat with real GGUF models you upload (.gguf)\n"
                "- Learn from every conversation (k-NN memory, Markov patterns)\n"
                "- Improve from your 👍/👎 feedback\n"
                "- Keep projects separate so context stays clean\n"
                "- Run 100% offline — zero external calls\n"
                f"Right now I hold {memories} memories. Teach me more in Chat, "
                "or upload a model in the Models tab.")
        if "how do you learn" in q or "learning" in q:
            return ("Real algorithms, all local: TF-IDF-style k-NN finds similar past "
                    "exchanges, Markov chains learn word patterns, and your feedback "
                    "re-weights or forgets memories. Everything is configurable in "
                    "Settings → Learning.")
        if "privacy" in q or "security" in q or "leak" in q:
            return ("Zero Trust • Zero Leakage • 100% Local. No third-party APIs, no "
                    "telemetry, no internet calls. Your data stays in this folder.")
        if memories == 0:
            return ("I don't know much yet — I'm a blank slate by design. Chat with me, "
                    "teach me answers, or upload a .gguf model in the Models tab and "
                    "I'll think with it.")
        return (f"I'm still learning about that ({memories} memories so far). Tell me "
                "more, or rate my earlier answers so I know what worked.")

    def generate(self, query, project=None, session_id=None, history=None):
        started = time.time()
        source = None
        response = ""
        try:
            llm = self._get_llm()
        except Exception as exc:
            llm = None
            load_error = type(exc).__name__
        else:
            load_error = None
        if llm is not None:
            model_cfg = self.settings.get("model", {})
            learn = self.settings.get("learning", {})
            system_prompt = self._build_system_prompt()
            context_hits = []
            if learn.get("knn_enabled", True):
                context_hits = self.find_similar(
                    query, k=int(learn.get("context_memories", 3)), threshold=0.0,
                    project=project)
            parts = []
            if system_prompt:
                parts.append(system_prompt)
            if context_hits:
                facts = "\n".join(f"- Q: {h['query']} → A: {h['response']}"
                                  for _, h in context_hits)
                parts.append("Things you remember from past chats:\n" + facts)
            parts.append("Recent conversation:")
            for turn in (history or [])[-6:]:
                parts.append(f"User: {turn.get('user', '')}\nAssistant: {turn.get('ai', '')}")
            parts.append(f"User: {query}\nAssistant:")
            prompt = "\n\n".join(parts)
            stop = list(model_cfg.get("stop") or []) + ["User:"]
            try:
                out = llm.create_completion(
                    prompt=prompt,
                    max_tokens=int(model_cfg.get("max_tokens", 512)),
                    temperature=float(model_cfg.get("temperature", 0.8)),
                    top_p=float(model_cfg.get("top_p", 0.95)),
                    top_k=int(model_cfg.get("top_k", 40)),
                    repeat_penalty=float(model_cfg.get("repeat_penalty", 1.1)),
                    stop=stop,
                )
                response = (out.get("choices") or [{}])[0].get("text", "").strip()
                source = "gguf"
            except Exception as exc:
                response, source = self._fallback_response(query, project)
                source = f"{source} (gguf-error: {type(exc).__name__})"
        else:
            response, source = self._fallback_response(query, project)
            if load_error:
                source = f"{source} (gguf-error: {load_error})"

        if self.settings.get("agent", {}).get("use_emojis", True) and source == "fallback":
            response += " " + random.choice(["✨", "💡", "🎯", "🧠", "⚡"])
        elapsed_ms = int((time.time() - started) * 1000)
        return {"text": response, "source": source, "elapsed_ms": elapsed_ms}

    def chat(self, query, project=None, session_id=None, history=None):
        result = self.generate(query, project, session_id, history)
        self.save_conversation(query, result["text"], project, session_id, result["source"])
        if self.settings.get("learning", {}).get("auto_learn", True) and \
           self.settings.get("learning", {}).get("enabled", True):
            self.save_memory(query, result["text"], project)
        return result

    # ------------------------------------------------------------------ misc
    def list_conversations(self, project=None, limit=50):
        with self._db_lock:
            if project:
                rows = self.db.execute(
                    "SELECT id, user, ai, project, source, timestamp FROM conversations "
                    "WHERE project = ? ORDER BY id DESC LIMIT ?",
                    (project, limit)).fetchall()
            else:
                rows = self.db.execute(
                    "SELECT id, user, ai, project, source, timestamp FROM conversations "
                    "ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        return [{"id": r[0], "user": r[1], "ai": r[2], "project": r[3],
                 "source": r[4], "timestamp": r[5]} for r in rows]

    def list_memories(self, limit=200):
        with self._db_lock:
            rows = self.db.execute(
                "SELECT id, query, response, project, weight, uses, timestamp "
                "FROM memories ORDER BY weight DESC, timestamp DESC LIMIT ?",
                (limit,)).fetchall()
        return [{"id": r[0], "query": r[1], "response": r[2], "project": r[3],
                 "weight": r[4], "uses": r[5], "timestamp": r[6]} for r in rows]

    def delete_memory(self, memory_id):
        with self._db_lock:
            self.db.execute("DELETE FROM memories WHERE id = ?", (memory_id,))
            self.db.commit()
        self.knn = [m for m in self.knn if m["id"] != memory_id]
        return {"deleted": memory_id}

    def clear_memories(self):
        with self._db_lock:
            self.db.execute("DELETE FROM memories")
            self.db.commit()
        self.knn = []
        self.markov = defaultdict(list)
        return {"cleared": True}

    def list_projects(self):
        with self._db_lock:
            rows = self.db.execute("SELECT name, created_at FROM projects ORDER BY name").fetchall()
        return [{"name": r[0], "created_at": r[1]} for r in rows]

    def ensure_project(self, name):
        name = (name or "").strip()
        if not name:
            raise ValueError("Project name required")
        with self._db_lock:
            self.db.execute("INSERT OR IGNORE INTO projects (name) VALUES (?)", (name,))
            self.db.commit()
        return {"name": name}

    def delete_project(self, name):
        with self._db_lock:
            self.db.execute("DELETE FROM projects WHERE name = ?", (name,))
            self.db.execute("DELETE FROM conversations WHERE project = ?", (name,))
            self.db.execute("DELETE FROM memories WHERE project = ?", (name,))
            self.db.commit()
        self.rebuild_learning()
        return {"deleted": name}

    def stats(self):
        with self._db_lock:
            convos = self.db.execute("SELECT COUNT(*) FROM conversations").fetchone()[0]
            mems = self.db.execute("SELECT COUNT(*) FROM memories").fetchone()[0]
            feedback = self.db.execute(
                "SELECT kind, COUNT(*) FROM feedback GROUP BY kind").fetchall()
            projects = self.db.execute("SELECT COUNT(*) FROM projects").fetchone()[0]
        fb = {kind: count for kind, count in feedback}
        good = fb.get("good", 0)
        bad = fb.get("bad", 0)
        transitions = sum(len(v) for v in self.markov.values())
        learning_score = 0
        if mems:
            learning_score = min(100, int(mems * 2 + good * 5 - bad * 2))
        return {
            "total_conversations": convos,
            "total_memories": mems,
            "markov_transitions": transitions,
            "projects": projects,
            "feedback_good": good,
            "feedback_bad": bad,
            "learning_score": max(0, learning_score),
            "db_size_bytes": os.path.getsize(DB_PATH) if os.path.exists(DB_PATH) else 0,
            "backend": self._active_backend(),
        }

    def export_data(self):
        with self._db_lock:
            conversations = self.db.execute(
                "SELECT id, user, ai, project, source, timestamp FROM conversations").fetchall()
            memories = self.db.execute(
                "SELECT id, query, response, project, weight, uses, timestamp FROM memories").fetchall()
        return {
            "exported_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "settings": self.settings,
            "conversations": [{"id": r[0], "user": r[1], "ai": r[2], "project": r[3],
                               "source": r[4], "timestamp": r[5]} for r in conversations],
            "memories": [{"id": r[0], "query": r[1], "response": r[2], "project": r[3],
                          "weight": r[4], "uses": r[5], "timestamp": r[6]} for r in memories],
        }

    def factory_reset(self, keep_models=True, keep_settings=False):
        with self._db_lock:
            self.db.executescript(
                "DELETE FROM conversations; DELETE FROM memories; "
                "DELETE FROM feedback; DELETE FROM projects;")
            self.db.execute(
                "INSERT INTO projects (name) VALUES (?)",
                (config.DEFAULT_SETTINGS["ui"]["default_project"],))
            self.db.commit()
        self.knn = []
        self.markov = defaultdict(list)
        if not keep_settings:
            self.settings = config.reset_settings()
        else:
            config.save_settings(self.settings)
        if not keep_models:
            for name in os.listdir(MODELS_DIR):
                path = os.path.join(MODELS_DIR, name)
                if os.path.isfile(path):
                    os.remove(path)
            self.settings.setdefault("model", {})["active"] = None
            config.save_settings(self.settings)
        self.reload_model()
        return {"reset": True, "keep_models": keep_models, "keep_settings": keep_settings}
