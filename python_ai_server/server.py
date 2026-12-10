#!/usr/bin/env python3
"""KOMMANDRA AI - local server.

Pure Python standard library. Serves the dashboard and a JSON API.
Optional: install llama-cpp-python for real .gguf inference.

Security: set KOMMANDRA_PASSWORD (env) or enable auth in settings.json to
require password login. Recommended whenever the server is reachable beyond
127.0.0.1 (cloud, LAN, containers).
"""
import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

import config
import security
from engine import Engine, LLAMA_CPP_AVAILABLE

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DASHBOARD_PATH = os.path.join(BASE_DIR, "dashboard.html")

MAX_UPLOAD = 100 * 1024 * 1024 * 1024  # 100 GB, gguf models are big

engine = Engine(config.load_settings())

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Content-Security-Policy": (
        "default-src 'self'; script-src 'self' 'unsafe-inline'; "
        "style-src 'self' 'unsafe-inline'; connect-src 'self'; "
        "img-src 'self' data:; frame-ancestors 'none'"
    ),
}

limiter = security.LoginRateLimiter(
    engine.settings.get("security", {}).get("max_login_attempts", 5),
    int(engine.settings.get("security", {}).get("lockout_minutes", 15)) * 60)


def ensure_security_bootstrap():
    """Set up auth secret + password from env or generate on first need."""
    sec = engine.settings.setdefault("security", {})
    changed = False
    env_password = os.environ.get("KOMMANDRA_PASSWORD")
    if env_password:
        sec["password_hash"] = security.hash_password(env_password)
        sec["auth_enabled"] = True
        changed = True
    if not sec.get("secret"):
        sec["secret"] = security.new_secret()
        changed = True
    if changed:
        config.save_settings(engine.settings)
        engine.settings = config.load_settings()


def auth_enabled():
    sec = engine.settings.get("security", {})
    return bool(sec.get("auth_enabled") and sec.get("password_hash"))


ensure_security_bootstrap()


def generated_password_notice():
    """If auth is on but no password was ever set, generate one and log it once."""
    sec = engine.settings.get("security", {})
    if sec.get("auth_enabled") and not sec.get("password_hash"):
        password = security.new_password()
        sec["password_hash"] = security.hash_password(password)
        config.save_settings(engine.settings)
        engine.settings = config.load_settings()
        print("  !!! Auth enabled but no password existed.")
        print(f"  !!! Generated temporary password: {password}")
        print("  !!! Change it immediately (Settings -> Security).")


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    # ------------------------------------------------------------ utilities
    def _send(self, status, body, content_type="application/json; charset=utf-8",
              extra_headers=None):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        for key, value in SECURITY_HEADERS.items():
            self.send_header(key, value)
        if extra_headers:
            for key, value in extra_headers.items():
                self.send_header(key, value)
        self.end_headers()
        self.wfile.write(body)

    def _json(self, payload, status=200, extra_headers=None):
        body = json.dumps(payload, default=str).encode("utf-8")
        self._send(status, body, extra_headers=extra_headers)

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
        self._send(200, body, content_type, {"Cache-Control": "no-cache"})

    def _client_ip(self):
        forwarded = self.headers.get("X-Forwarded-For")
        if forwarded:
            return forwarded.split(",")[0].strip()
        return self.client_address[0] if self.client_address else "unknown"

    def _is_https(self):
        return self.headers.get("X-Forwarded-Proto", "").lower() == "https"

    def _session_token(self):
        cookie = self.headers.get("Cookie", "")
        for part in cookie.split(";"):
            if part.strip().startswith("kommandra_session="):
                return part.strip().split("=", 1)[1]
        return None

    def _is_authenticated(self):
        if not auth_enabled():
            return True
        token = self._session_token()
        if not token:
            return False
        return security.verify_session_token(
            token, engine.settings["security"]["secret"])

    def log_message(self, fmt, *args):
        pass

    # ---------------------------------------------------------------- auth
    def _guard(self, route, method):
        """Return True if the request may proceed."""
        public = (
            (method == "GET" and route in ("/", "/login", "/dashboard"))
            or (method == "POST" and route == "/api/login")
            or (method == "GET" and route == "/api/health")
        )
        if public or self._is_authenticated():
            if (method == "POST" and auth_enabled()
                    and route != "/api/login"
                    and self.headers.get("X-Kommandra") != "1"):
                self._error("Missing X-Kommandra header (CSRF protection)", 403)
                return False
            return True
        if method == "GET" and route not in ("/api",) and not route.startswith("/api/"):
            self._file("login.html", "text/html; charset=utf-8")
        else:
            self._json({"error": "Authentication required", "status": 401}, 401)
        return False

    # ---------------------------------------------------------------- GET
    def do_GET(self):
        parsed = urlparse(self.path)
        route = parsed.path.rstrip("/") or "/"
        try:
            if route == "/api/health":
                if auth_enabled():
                    return self._json({"status": "ok"})
                return self._json({"status": "ok", "version": "2.1.0",
                                   "llama_cpp": LLAMA_CPP_AVAILABLE,
                                   **engine.model_status()})
            if not self._guard(route, "GET"):
                return
            if route in ("/", "/dashboard"):
                self._file("dashboard.html", "text/html; charset=utf-8")
            elif route == "/login":
                self._file("login.html", "text/html; charset=utf-8")
            elif route == "/api/stats":
                self._json(engine.stats())
            elif route == "/api/settings":
                self._json(self._safe_settings())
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
                self._send(200, body, "application/json", {
                    "Content-Disposition": 'attachment; filename="kommandra-export.json"'})
            else:
                self._error("Unknown endpoint", 404)
        except BrokenPipeError:
            pass
        except Exception as exc:
            self._error(f"Internal error: {exc}", 500)

    def _safe_settings(self):
        """Settings without secrets."""
        safe = json.loads(json.dumps(engine.settings, default=str))
        safe.get("security", {}).pop("password_hash", None)
        safe.get("security", {}).pop("secret", None)
        return safe

    # --------------------------------------------------------------- POST
    def do_POST(self):
        parsed = urlparse(self.path)
        route = parsed.path.rstrip("/")
        params = parse_qs(parsed.query)
        try:
            if route == "/api/login":
                return self._handle_login()
            if not self._guard(route, "POST"):
                return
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
                data.pop("security", None)
                engine.settings = config.save_settings(
                    _deep_update(engine.settings, data))
                engine.reload_model()
                self._json({"status": "saved", "settings": self._safe_settings()})
            elif route == "/api/settings/reset":
                engine.settings = config.reset_settings()
                ensure_security_bootstrap()
                engine.reload_model()
                self._json({"status": "reset", "settings": self._safe_settings()})
            elif route == "/api/factory-reset":
                data = self._body()
                keep_auth = bool(data.get("keep_auth", True))
                sec_backup = json.loads(json.dumps(
                    engine.settings.get("security", {})))
                result = engine.factory_reset(
                    keep_models=bool(data.get("keep_models", True)),
                    keep_settings=bool(data.get("keep_settings", False)))
                if keep_auth:
                    engine.settings["security"] = sec_backup
                    config.save_settings(engine.settings)
                    engine.settings = config.load_settings()
                self._json(result)
            elif route == "/api/security/password":
                self._handle_change_password()
            elif route == "/api/security/logout":
                self._json({"ok": True}, extra_headers={
                    "Set-Cookie": "kommandra_session=; Path=/; HttpOnly; "
                                  "SameSite=Strict; Max-Age=0"})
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

    # ------------------------------------------------------------- security
    def _handle_login(self):
        ip = self._client_ip()
        if limiter.is_locked(ip):
            retry = max(1, limiter.retry_after(ip) // 60 + 1)
            return self._json(
                {"error": f"Too many attempts. Locked for ~{retry} more minutes.",
                 "status": 429}, 429)
        data = self._body()
        password = data.get("password") or ""
        sec = engine.settings.get("security", {})
        if not security.verify_password(password, sec.get("password_hash")):
            limiter.record_failure(ip)
            return self._json({"error": "Wrong password.", "status": 401}, 401)
        limiter.reset(ip)
        ttl = int(sec.get("session_ttl_hours", 12)) * 3600
        token = security.make_session_token(sec["secret"], ttl)
        cookie = (f"kommandra_session={token}; Path=/; HttpOnly; "
                  f"SameSite=Strict; Max-Age={ttl}")
        if self._is_https():
            cookie += "; Secure"
        self._json({"ok": True}, extra_headers={"Set-Cookie": cookie})

    def _handle_change_password(self):
        data = self._body()
        current = data.get("current_password") or ""
        new = data.get("new_password") or ""
        sec = engine.settings.get("security", {})
        if not security.verify_password(current, sec.get("password_hash")):
            return self._error("Current password is wrong.", 401)
        if len(new) < 8:
            return self._error("New password must be at least 8 characters.")
        sec["password_hash"] = security.hash_password(new)
        sec["auth_enabled"] = True
        config.save_settings(engine.settings)
        engine.settings = config.load_settings()
        self._json({"ok": True})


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
    host = os.environ.get("KOMMANDRA_HOST", host)
    port = int(os.environ.get("KOMMANDRA_PORT", port))
    auth_on = auth_enabled()
    exposed = host not in ("127.0.0.1", "localhost", "::1")
    server = ThreadingHTTPServer((host, port), Handler)
    print("=" * 60)
    print(f"  KOMMANDRA AI v2.1  ->  http://{host}:{port}")
    print(f"  Backend: {engine._active_backend()}"
          + ("" if LLAMA_CPP_AVAILABLE else "  (pip install llama-cpp-python for .gguf)"))
    print(f"  Models dir: {os.path.join(BASE_DIR, 'models')}")
    print(f"  Memories: {len(engine.knn)}")
    print(f"  Auth: {'ON (password required)' if auth_on else 'OFF'}")
    if exposed and not auth_on:
        print("  *** WARNING: server is reachable beyond localhost with auth OFF.")
        print("  *** Set KOMMANDRA_PASSWORD or enable auth in settings.json.")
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
