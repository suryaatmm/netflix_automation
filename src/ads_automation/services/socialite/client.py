from __future__ import annotations

import os
import subprocess
import time
from datetime import datetime
from pathlib import Path
from typing import Any

from ads_automation.services.browser.chrome import get_chrome_executable_path
from ads_automation.services.browser.session import BrowserSessionManager
from ads_automation.services.socialite.runtime import log_message


class SocialiteClient:
    """
    Low-level Socialite integration.

    Responsibilities:
    - Launch a persistent Chrome profile for reusable login sessions.
    - Scrape post details from Socialite with Playwright.
    - Download every asset attached to a Socialite post.
    """

    def __init__(
        self,
        *,
        headless: bool = False,
        manual_login_timeout_ms: int = 300000,
        browser_session: BrowserSessionManager | None = None,
    ) -> None:
        self._headless = headless
        self._manual_login_timeout_ms = manual_login_timeout_ms
        self._browser_session = browser_session

    def fetch_raw_payload(
        self,
        socialite_url: str,
        source_platform: str,
        *,
        download_dir: str,
        browser_profile_dir: str = "",
    ) -> dict[str, Any]:
        if self._browser_session is not None:
            return self._browser_session.run(
                self._fetch_raw_payload_in_shared_session,
                socialite_url,
                source_platform,
                download_dir,
                browser_profile_dir,
            )

        sync_playwright, pw_timeout = self._load_playwright()

        with sync_playwright() as playwright:
            context = self._launch_automation_context(
                playwright=playwright,
                browser_profile_dir=browser_profile_dir,
            )
            try:
                return self._scrape_socialite(
                    context=context,
                    socialite_url=socialite_url,
                    source_platform=source_platform,
                    download_dir=download_dir,
                    pw_timeout=pw_timeout,
                )
            finally:
                context.close()

    def _fetch_raw_payload_in_shared_session(
        self,
        session: BrowserSessionManager,
        socialite_url: str,
        source_platform: str,
        download_dir: str,
        browser_profile_dir: str,
    ) -> dict[str, Any]:
        context = session.ensure_context(browser_profile_dir)
        return self._scrape_socialite(
            context=context,
            socialite_url=socialite_url,
            source_platform=source_platform,
            download_dir=download_dir,
            pw_timeout=session.pw_timeout,
        )

    def open_login_browser(
        self,
        *,
        browser_profile_dir: str = "",
        extra_urls: list[str] | None = None,
    ) -> subprocess.Popen:
        if self._browser_session is not None:
            urls = ["https://socialite.prod.netflixstudios.com", *(extra_urls or [])]
            self._browser_session.open_urls(urls, browser_profile_dir=browser_profile_dir)
            class SharedSessionProcess:
                pid = 0
            return SharedSessionProcess()  # type: ignore[return-value]

        chrome_path = get_chrome_executable_path()
        profile_dir = self._get_automation_profile_dir(browser_profile_dir)
        profile_dir.mkdir(parents=True, exist_ok=True)

        urls = [
            "https://socialite.prod.netflixstudios.com",
            *(extra_urls or []),
        ]
        cmd = [
            chrome_path,
            f"--user-data-dir={profile_dir}",
            "--no-first-run",
            "--no-default-browser-check",
            *urls,
        ]
        log_message(f"Opening login browser with command: {cmd}")
        return subprocess.Popen(cmd, start_new_session=True)

    def _load_playwright(self):
        try:
            from playwright.sync_api import TimeoutError as PwTimeout
            from playwright.sync_api import sync_playwright
        except ImportError as exc:
            raise RuntimeError(
                "Playwright is not installed. Install project dependencies before running browser automation."
            ) from exc

        return sync_playwright, PwTimeout

    def _get_automation_profile_dir(self, browser_profile_dir: str) -> Path:
        if browser_profile_dir.strip():
            return Path(browser_profile_dir).expanduser()

        env_override = os.getenv("SOCIALITE_PROFILE_DIR")
        if env_override:
            return Path(env_override).expanduser()

        local_app_data = os.getenv("LOCALAPPDATA")
        if local_app_data:
            return Path(local_app_data) / "ads-automation" / "socialite-profile"

        return Path(__file__).resolve().parents[4] / ".profiles" / "socialite-profile"

    def _launch_automation_context(self, *, playwright, browser_profile_dir: str):
        chrome_path = get_chrome_executable_path()
        profile_dir = self._get_automation_profile_dir(browser_profile_dir)
        profile_dir.mkdir(parents=True, exist_ok=True)
        log_message("Launching automation Chrome profile")
        log_message(f"Chrome executable: {chrome_path}")
        log_message(f"Automation profile dir: {profile_dir}")

        return playwright.chromium.launch_persistent_context(
            user_data_dir=str(profile_dir),
            executable_path=chrome_path,
            headless=self._headless,
            accept_downloads=True,
            ignore_default_args=["--enable-automation"],
            args=[
                "--no-first-run",
                "--no-default-browser-check",
                "--disable-blink-features=AutomationControlled",
                "--disable-infobars",
            ],
        )

    def _wait_for_manual_login(
        self,
        page,
        *,
        service_name: str,
        ready_selector: str,
        login_url_markers: tuple[str, ...],
        pw_timeout,
    ) -> None:
        log_message(f"Waiting for manual {service_name} login in automation browser")
        page.bring_to_front()
        deadline = time.time() + (self._manual_login_timeout_ms / 1000)

        while time.time() < deadline:
            if not any(marker in page.url.lower() for marker in login_url_markers):
                try:
                    page.wait_for_selector(ready_selector, timeout=3000)
                    log_message(f"{service_name} login completed")
                    return
                except pw_timeout:
                    pass
            page.wait_for_timeout(2000)

        raise RuntimeError(
            f"{service_name} login was not completed within {self._manual_login_timeout_ms / 1000:.0f} seconds."
        )

    def _extract_detail_fields(self, page) -> dict[str, str]:
        fields: dict[str, str] = {}
        detail_nodes = page.locator("[data-testid^='postDrawer_']").all()

        for node in detail_nodes:
            try:
                test_id = node.get_attribute("data-testid") or ""
                if not test_id.startswith("postDrawer_"):
                    continue
                if "tabs_" in test_id:
                    continue

                label = test_id.removeprefix("postDrawer_").replace("_", " ").strip()
                value = node.inner_text().strip()
                if label and value:
                    fields[label] = value
            except Exception:
                continue

        return fields

    def _guess_asset_type(self, filename: str) -> str:
        suffix = Path(filename).suffix.lower()
        if suffix in {".jpg", ".jpeg", ".png", ".webp", ".gif"}:
            return "image"
        if suffix in {".mp4", ".mov", ".m4v", ".avi"}:
            return "video"
        return "file"

    def _download_assets(self, page, *, download_dir: Path) -> list[dict[str, Any]]:
        asset_cards = page.locator("[data-testid^='AssetCard_']").all()
        log_message(f"Found {len(asset_cards)} asset(s)")

        assets: list[dict[str, Any]] = []
        for index, card in enumerate(asset_cards, start=1):
            asset_id = card.get_attribute("data-testid") or f"asset_{index}"
            log_message(f"Downloading {index}/{len(asset_cards)}: {asset_id}")
            asset_record: dict[str, Any] = {
                "asset_id": asset_id,
                "asset_name": "",
                "asset_type": "file",
                "local_path": "",
                "status": "pending",
            }
            try:
                asset_name_candidates = card.locator("[title], img, video")
                if asset_name_candidates.count() > 0:
                    asset_record["asset_name"] = (
                        asset_name_candidates.first.get_attribute("title")
                        or asset_name_candidates.first.get_attribute("alt")
                        or ""
                    )

                card.get_by_test_id("AssetMenu").click()
                page.wait_for_timeout(500)
                with page.expect_download() as download_info:
                    page.get_by_test_id("AssetMenuDownloadAsset").click()
                    self._confirm_confidential_download_if_prompted(page)
                download = download_info.value
                destination = download_dir / download.suggested_filename
                download.save_as(str(destination))

                asset_record["asset_name"] = asset_record["asset_name"] or download.suggested_filename
                asset_record["asset_type"] = self._guess_asset_type(download.suggested_filename)
                asset_record["local_path"] = str(destination)
                asset_record["status"] = "downloaded"
                log_message(f"Saved asset: {destination}")
            except Exception as exc:
                asset_record["status"] = "failed"
                asset_record["error"] = str(exc)
                log_message(f"Failed to download {asset_id}: {exc}")

            assets.append(asset_record)

        return assets

    def _confirm_confidential_download_if_prompted(self, page) -> None:
        modal = page.locator("[data-testid='hawkins-modal-root']")
        try:
            modal.wait_for(state="visible", timeout=2500)
        except Exception:
            return

        log_message("Confidential asset modal detected; confirming download")
        modal.get_by_role("button", name="Download").click()
        try:
            modal.wait_for(state="hidden", timeout=5000)
        except Exception:
            log_message("Confidential asset modal did not close after confirming download")

    def _scrape_socialite(
        self,
        *,
        context,
        socialite_url: str,
        source_platform: str,
        download_dir: str,
        pw_timeout,
    ) -> dict[str, Any]:
        log_message(f"Scraping Socialite URL: {socialite_url}")

        download_path = Path(download_dir).expanduser()
        download_path.mkdir(parents=True, exist_ok=True)

        page = context.new_page()
        try:
            page.goto(socialite_url, wait_until="domcontentloaded")

            if "login" in page.url.lower() or "signin" in page.url.lower():
                self._wait_for_manual_login(
                    page,
                    service_name="Socialite",
                    ready_selector="[data-testid='postDrawer_tabs_Details']",
                    login_url_markers=("login", "signin"),
                    pw_timeout=pw_timeout,
                )

            page.wait_for_selector("[data-testid='postDrawer_tabs_Details']", timeout=60000)
            page.get_by_test_id("postDrawer_tabs_Details").click()
            page.wait_for_timeout(1000)

            detail_fields = self._extract_detail_fields(page)
            copy_text = detail_fields.get("Copy", "")
            platform = detail_fields.get("Platform", source_platform)
            post_date_raw = detail_fields.get("Post Date", "")
            post_date_lines = [line.strip() for line in post_date_raw.splitlines() if line.strip()]
            post_date_utc = post_date_lines[0] if post_date_lines else ""
            post_date_local = post_date_lines[1] if len(post_date_lines) > 1 else ""

            page.get_by_test_id("postDrawer_tabs_Assets").click()
            page.wait_for_selector("[data-testid^='AssetCard_']", timeout=30000)
            page.wait_for_timeout(1000)
            assets = self._download_assets(page, download_dir=download_path)

            downloaded_files = [asset["local_path"] for asset in assets if asset.get("local_path")]
            return {
                "socialite_url": socialite_url,
                "source_platform": source_platform,
                "platform": platform,
                "copy_text": copy_text,
                "post_date_utc": post_date_utc,
                "post_date_local": post_date_local,
                "details": detail_fields,
                "assets": assets,
                "downloaded_files": downloaded_files,
                "download_dir": str(download_path),
                "scraped_at": datetime.now().isoformat(),
            }
        finally:
            page.close()
