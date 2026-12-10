#!/usr/bin/env python3
"""KOMMANDRA AI - local server.

Pure Python standard library. Serves the dashboard and a JSON API.
Optional: install llama-cpp-python for real .gguf inference.
"""
import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

import config
from engine import Engine, LLAMA_CPP_AVAILABLE

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DASHBOARD_PATH = os.path.join(BASE_DIR, "dashboard.html")

MAX_UPLOAD = 100 * 1024 * 1024 * 1024  # 100 GB, gguf models are big

engine = Engine(config.load_settings())


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    # ------------------------------------------------------------ utilities
    def _json(self, payload, status=200):
        body = json.dumps(payload, default=str).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _error(self, message, status=400):
        self._json({"error": message, "status": status}, status=status)

    def _body(self):
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0:
            return {}
        raw = self.rfile.read(length)
        if not raw:
            return {}
        try:
            return json.loads(raw.decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            raise ValueError("Invalid JSON body")

    def _file(self, filename, content_type):
        path = os.path.join(BASE_DIR, filename)
        if not os.path.exists(path):
            self._error("Not found", 404)
            return
        with open(path, "rb") as fh:
            body = fh.read()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        pass

    # ---------------------------------------------------------------- GET
    def do_GET(self):
        parsed = urlparse(self.path)
        route = parsed.path.rstrip("/") or "/"
        try:
            if route in ("/", "/dashboard"):
                self._file("dashboard.html", "text/html; charset=utf-8")
            elif route == "/api/health":
                self._json({"status": "ok", "version": "2.0.0",
                            "llama_cpp": LLAMA_CPP_AVAILABLE,
                            **engine.model_status()})
            elif route == "/api/stats":
                self._json(engine.stats())
            elif route == "/api/settings":
                self._json(engine.settings)
            elif route == "/api/models":
                self._json({"models": engine.list_models(), **engine.model_status()})
            elif route == "/api/conversations":
                params = parse_qs(parsed.query)
                limit = min(int(params.get("limit", ["50"])[0]), 500)
                self._json({"history": engine.list_conversations(
                    params.get("project", [None])[0], limit)})
            elif route == "/api/memories":
                params = parse_qs(parsed.query)
                limit = min(int(params.get("limit", ["200"])[0]), 2000)
                self._json({"memories": engine.list_memories(limit)})
            elif route == "/api/projects":
                self._json({"projects": engine.list_projects()})
            elif route == "/api/export":
                data = engine.export_data()
                body = json.dumps(data, indent=2, default=str).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Disposition",
                                 'attachment; filename="kommandra-export.json"')
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            else:
                self._error("Unknown endpoint", 404)
        except BrokenPipeError:
            pass
        except Exception as exc:
            self._error(f"Internal error: {exc}", 500)

    # --------------------------------------------------------------- POST
    def do_POST(self):
        parsed = urlparse(self.path)
        route = parsed.path.rstrip("/")
        params = parse_qs(parsed.query)
        try:
            if route == "/api/chat":
                data = self._body()
                query = (data.get("message") or data.get("query") or "").strip()
                if not query:
                    return self._error("message is required")
                result = engine.chat(
                    query,
                    project=data.get("project") or
                    engine.settings.get("ui", {}).get("default_project", "default"),
                    session_id=data.get("session_id"),
                    history=data.get("history"),
                )
                self._json({"status": "success", **result})
            elif route == "/api/settings":
                data = self._body()
                engine.settings = config.save_settings(
                    _deep_update(engine.settings, data))
                engine.reload_model()
                self._json({"status": "saved", "settings": engine.settings})
            elif route == "/api/settings/reset":
                engine.settings = config.reset_settings()
                engine.reload_model()
                self._json({"status": "reset", "settings": engine.settings})
            elif route == "/api/factory-reset":
                data = self._body()
                result = engine.factory_reset(
                    keep_models=bool(data.get("keep_models", True)),
                    keep_settings=bool(data.get("keep_settings", False)))
                self._json(result)
            elif route == "/api/models/upload":
                filename = (params.get("filename", [""])[0] or
                            self.headers.get("X-Filename", ""))
                length = int(self.headers.get("Content-Length") or 0)
                if length <= 0:
                    return self._error("Empty upload")
                if length > MAX_UPLOAD:
                    return self._error("File too large", 413)
                data = self.rfile.read(length)
                saved = engine.save_model_upload(filename, data)
                self._json({"status": "uploaded", **saved})
            elif route == "/api/models/activate":
                data = self._body()
                self._json(engine.activate_model(data.get("name")))
            elif route == "/api/models/delete":
                data = self._body()
                self._json(engine.delete_model(data.get("name", "")))
            elif route == "/api/feedback":
                data = self._body()
                kind = data.get("kind")
                if kind not in ("good", "bad"):
                    return self._error("kind must be good or bad")
                key = data.get("message_key") or ""
                self._json(engine.apply_feedback(key, kind))
            elif route == "/api/memories/delete":
                data = self._body()
                self._json(engine.delete_memory(data.get("id", "")))
            elif route == "/api/memories/clear":
                self._json(engine.clear_memories())
            elif route == "/api/projects/create":
                data = self._body()
                self._json(engine.ensure_project(data.get("name", "")))
            elif route == "/api/projects/delete":
                data = self._body()
                self._json(engine.delete_project(data.get("name", "")))
            elif route == "/api/onboarding":
                data = self._body()
                if data.get("done"):
                    engine.settings.setdefault("ui", {})["onboarded"] = True
                    config.save_settings(engine.settings)
                self._json({"onboarded": engine.settings["ui"]["onboarded"]})
            else:
                self._error("Unknown endpoint", 404)
        except ValueError as exc:
            self._error(str(exc), 400)
        except BrokenPipeError:
            pass
        except Exception as exc:
            self._error(f"Internal error: {exc}", 500)


def _deep_update(base, override):
    for key, value in (override or {}).items():
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            _deep_update(base[key], value)
        else:
            base[key] = value
    return base


def run():
    host = engine.settings.get("server", {}).get("host", "127.0.0.1")
    port = int(engine.settings.get("server", {}).get("port", 8000))
    if "--host" in sys.argv:
        host = sys.argv[sys.argv.index("--host") + 1]
    if "--port" in sys.argv:
        port = int(sys.argv[sys.argv.index("--port") + 1])
    server = ThreadingHTTPServer((host, port), Handler)
    print("=" * 60)
    print(f"  KOMMANDRA AI v2.0  ->  http://{host}:{port}")
    print(f"  Backend: {engine._active_backend()}"
          + ("" if LLAMA_CPP_AVAILABLE else "  (pip install llama-cpp-python for .gguf)"))
    print(f"  Models dir: {os.path.join(BASE_DIR, 'models')}")
    print(f"  Memories: {len(engine.knn)}")
    print("  Ctrl+C to stop. 100% local, zero external calls.")
    print("=" * 60)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down.")
    finally:
        engine.close()
        server.server_close()


if __name__ == "__main__":
    run()
