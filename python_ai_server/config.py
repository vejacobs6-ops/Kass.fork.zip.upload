"""KOMMANDRA AI - configuration and factory defaults.

Everything the user can customise lives in settings.json next to this file.
Unknown keys in settings.json are preserved on save so upgrades never wipe
customisation. Reset to factory defaults via the API or by deleting the file.
"""
import copy
import json
import os
import threading

SETTINGS_FILE = os.environ.get(
    "KOMMANDRA_SETTINGS",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "settings.json"))

DEFAULT_SETTINGS = {
    "agent": {
        "name": "KOMMANDRA",
        "tagline": "Your private, local AI agent with real learning",
        "system_prompt": "",
        "style": "helpful",
        "use_emojis": True
    },
    "model": {
        "active": None,
        "backend": "auto",
        "n_ctx": 4096,
        "n_threads": 0,
        "n_gpu_layers": -1,
        "n_batch": 512,
        "temperature": 0.8,
        "top_p": 0.95,
        "top_k": 40,
        "repeat_penalty": 1.1,
        "max_tokens": 512,
        "stop": [],
        "verbose": False
    },
    "learning": {
        "enabled": True,
        "knn_enabled": True,
        "knn_k": 5,
        "knn_threshold": 0.30,
        "markov_enabled": True,
        "markov_order": 2,
        "markov_max_words": 40,
        "auto_learn": True,
        "reinforcement_enabled": True,
        "good_weight": 1.0,
        "bad_weight": 0.5,
        "forget_below": 0.1,
        "max_memories": 5000,
        "context_memories": 3
    },
    "server": {
        "host": "127.0.0.1",
        "port": 8000
    },
    "security": {
        "auth_enabled": False,
        "password_hash": None,
        "secret": None,
        "session_ttl_hours": 12,
        "max_login_attempts": 5,
        "lockout_minutes": 15
    },
    "ui": {
        "accent": "#7c3aed",
        "onboarded": False,
        "default_project": "default"
    }
}

DEEP_COPY_DEFAULTS = copy.deepcopy(DEFAULT_SETTINGS)

_lock = threading.Lock()


def _deep_merge(base, override):
    """Merge override into base recursively, returning a new dict."""
    result = copy.deepcopy(base)
    for key, value in (override or {}).items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = value
    return result


def load_settings():
    with _lock:
        if not os.path.exists(SETTINGS_FILE):
            return copy.deepcopy(DEFAULT_SETTINGS)
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as fh:
                stored = json.load(fh)
        except (json.JSONDecodeError, OSError):
            return copy.deepcopy(DEFAULT_SETTINGS)
        return _deep_merge(DEFAULT_SETTINGS, stored)


def save_settings(settings):
    with _lock:
        merged = _deep_merge(DEFAULT_SETTINGS, settings)
        tmp = SETTINGS_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(merged, fh, indent=2)
        os.replace(tmp, SETTINGS_FILE)
    return merged


def reset_settings():
    with _lock:
        if os.path.exists(SETTINGS_FILE):
            os.remove(SETTINGS_FILE)
    return copy.deepcopy(DEFAULT_SETTINGS)


def factory_defaults():
    return copy.deepcopy(DEEP_COPY_DEFAULTS)
