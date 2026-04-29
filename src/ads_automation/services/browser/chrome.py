from __future__ import annotations

import os
import platform
from pathlib import Path


def _existing_path(candidates: list[Path]) -> Path | None:
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return None


def get_chrome_executable_path() -> str:
    override = os.getenv("CHROME_EXECUTABLE_PATH")
    if override:
        return str(Path(override).expanduser())

    system = platform.system()
    if system == "Windows":
        candidates = [
            Path(os.getenv("PROGRAMFILES", "")) / "Google" / "Chrome" / "Application" / "chrome.exe",
            Path(os.getenv("PROGRAMFILES(X86)", "")) / "Google" / "Chrome" / "Application" / "chrome.exe",
            Path(os.getenv("LOCALAPPDATA", "")) / "Google" / "Chrome" / "Application" / "chrome.exe",
        ]
    elif system == "Darwin":
        candidates = [Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")]
    else:
        candidates = [
            Path("/usr/bin/google-chrome"),
            Path("/usr/bin/google-chrome-stable"),
            Path("/snap/bin/chromium"),
            Path("/usr/bin/chromium"),
            Path("/usr/bin/chromium-browser"),
        ]

    chrome_path = _existing_path(candidates)
    if chrome_path is None:
        raise FileNotFoundError(
            "Could not find Google Chrome. Set CHROME_EXECUTABLE_PATH to your Chrome executable."
        )
    return str(chrome_path)
