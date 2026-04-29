from __future__ import annotations

import threading
from datetime import datetime
from pathlib import Path


_LOG_LISTENERS: list[callable] = []
_LOG_LISTENERS_LOCK = threading.Lock()


def get_log_path() -> Path:
    return Path(__file__).resolve().parents[4] / "socialite_runtime.log"


def log_message(message: str) -> None:
    line = f"{datetime.now().isoformat()} - {message}"
    try:
        with get_log_path().open("a", encoding="utf-8") as file_handle:
            file_handle.write(f"{line}\n")
            file_handle.flush()
    except Exception:
        pass

    with _LOG_LISTENERS_LOCK:
        listeners = list(_LOG_LISTENERS)

    for listener in listeners:
        try:
            listener(line)
        except Exception:
            pass


def register_log_listener(listener) -> None:
    with _LOG_LISTENERS_LOCK:
        _LOG_LISTENERS.append(listener)


def unregister_log_listener(listener) -> None:
    with _LOG_LISTENERS_LOCK:
        if listener in _LOG_LISTENERS:
            _LOG_LISTENERS.remove(listener)
