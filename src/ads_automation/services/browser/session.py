from __future__ import annotations

import queue
import threading
from dataclasses import dataclass
import os
from pathlib import Path
from typing import Any, Callable

from ads_automation.services.browser.chrome import get_chrome_executable_path
from ads_automation.services.socialite.runtime import log_message


@dataclass
class _Task:
    func: Callable[..., Any]
    args: tuple[Any, ...]
    kwargs: dict[str, Any]
    result_queue: queue.Queue


class BrowserSessionManager:
    """
    Owns one persistent Playwright browser context on a dedicated worker thread.

    All browser automation runs on that worker so the application can keep the
    same tabs and login session alive across UI actions.
    """

    def __init__(self, *, headless: bool = False) -> None:
        self._headless = headless
        self._task_queue: queue.Queue[_Task | None] = queue.Queue()
        self._thread = threading.Thread(target=self._worker_loop, daemon=True)
        self._started = False
        self._start_lock = threading.Lock()
        self._startup_error: Exception | None = None

    def run(self, func: Callable[..., Any], *args: Any, **kwargs: Any) -> Any:
        self._ensure_started()
        if self._startup_error is not None:
            raise RuntimeError(f"Browser session failed to start: {self._startup_error}") from self._startup_error
        result_queue: queue.Queue = queue.Queue(maxsize=1)
        self._task_queue.put(_Task(func=func, args=args, kwargs=kwargs, result_queue=result_queue))
        success, payload = result_queue.get()
        if success:
            return payload
        raise payload

    def shutdown(self) -> None:
        if not self._started:
            return
        self._task_queue.put(None)
        self._thread.join(timeout=5)

    def _ensure_started(self) -> None:
        with self._start_lock:
            if self._started:
                return
            self._thread.start()
            self._started = True

    def _worker_loop(self) -> None:
        try:
            from playwright.sync_api import sync_playwright
        except Exception as exc:
            self._startup_error = exc
            return

        self._playwright = sync_playwright().start()
        self._pw_timeout = __import__("playwright.sync_api", fromlist=["TimeoutError"]).TimeoutError
        self._context = None
        self._profile_dir: str | None = None
        try:
            while True:
                task = self._task_queue.get()
                if task is None:
                    break

                try:
                    result = task.func(self, *task.args, **task.kwargs)
                    task.result_queue.put((True, result))
                except Exception as exc:
                    task.result_queue.put((False, exc))
        finally:
            try:
                if self._context is not None:
                    self._context.close()
            finally:
                self._playwright.stop()

    def ensure_context(self, browser_profile_dir: str = ""):
        profile_dir = self.resolve_profile_dir(browser_profile_dir)
        if self._context is not None and self._profile_dir == str(profile_dir):
            return self._context

        if self._context is not None:
            log_message("Closing existing automation context to switch profile")
            self._context.close()

        chrome_path = get_chrome_executable_path()
        profile_dir.mkdir(parents=True, exist_ok=True)
        self._profile_dir = str(profile_dir)
        log_message(f"Launching shared automation Chrome profile: {profile_dir}")
        self._context = self._playwright.chromium.launch_persistent_context(
            user_data_dir=self._profile_dir,
            executable_path=chrome_path,
            headless=self._headless,
            accept_downloads=True,
            ignore_default_args=["--enable-automation"],
            args=[
                "--no-first-run",
                "--no-default-browser-check",
                "--disable-blink-features=AutomationControlled",
                "--disable-infobars",
                "--disable-crash-reporter",
                "--disable-crashpad",
            ],
        )
        return self._context

    def resolve_profile_dir(self, browser_profile_dir: str) -> Path:
        raw_value = browser_profile_dir.strip()
        if raw_value and raw_value.lower() not in {"default profile", "default", "shared", "shared profile"}:
            candidate = Path(raw_value).expanduser()
            if candidate.is_absolute():
                return candidate

            app_support = Path.home() / ".netflix-ads-automation" / "profiles"
            return app_support / candidate

        env_override = os.getenv("SOCIALITE_PROFILE_DIR", "").strip()
        if env_override:
            return Path(env_override).expanduser()

        return Path.home() / ".netflix-ads-automation" / "profiles" / "shared-automation-profile"

    def open_urls(self, urls: list[str], browser_profile_dir: str = "") -> list[str]:
        def _open(session: BrowserSessionManager) -> list[str]:
            context = session.ensure_context(browser_profile_dir)
            opened: list[str] = []
            for url in urls:
                page = context.new_page()
                page.goto(url, wait_until="domcontentloaded")
                page.bring_to_front()
                opened.append(page.url)
                log_message(f"Opened shared tab: {page.url}")
            return opened

        return self.run(_open)

    @property
    def pw_timeout(self):
        return self._pw_timeout
