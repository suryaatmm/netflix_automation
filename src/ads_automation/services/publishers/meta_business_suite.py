from __future__ import annotations

import re
import time
from dataclasses import dataclass
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from ads_automation.core.enums import SocialPlatform
from ads_automation.core.models import CampaignData, OrchestrationRequest, PublishResult
from ads_automation.services.browser.session import BrowserSessionManager
from ads_automation.services.socialite.runtime import log_message


@dataclass(slots=True)
class MetaBusinessSuiteConfig:
    business_search_term: str = "test"
    target_option_text: str = ""
    facebook_page: str = ""
    instagram_page: str = ""


class MetaBusinessSuitePublisher:
    def __init__(self, browser_session: BrowserSessionManager) -> None:
        self._browser_session = browser_session

    def publish(self, request: OrchestrationRequest, campaign_data: CampaignData) -> PublishResult:
        config = self._build_config(request)
        return self._browser_session.run(self._publish_in_session, request, campaign_data, config)

    def _build_config(self, request: OrchestrationRequest) -> MetaBusinessSuiteConfig:
        raw = request.metadata.get("meta_business_suite", {})
        return MetaBusinessSuiteConfig(
            business_search_term=str(raw.get("business_search_term", "test")),
            target_option_text=str(raw.get("target_option_text", "")),
            facebook_page=str(raw.get("facebook_page", "")),
            instagram_page=str(raw.get("instagram_page", "")),
        )

    def _publish_in_session(
        self,
        session: BrowserSessionManager,
        request: OrchestrationRequest,
        campaign_data: CampaignData,
        config: MetaBusinessSuiteConfig,
    ) -> PublishResult:
        context = session.ensure_context(request.browser_profile_dir)
        page = context.new_page()
        try:
            page.goto("https://business.facebook.com/latest/", wait_until="domcontentloaded")

            if "login" in page.url.lower() or "checkpoint" in page.url.lower():
                self._wait_for_manual_login(
                    page,
                    service_name="Meta Business Suite",
                    ready_selector="[role='combobox'][aria-haspopup='listbox']",
                    login_url_markers=("login", "checkpoint"),
                    pw_timeout=session.pw_timeout,
                )

            page.wait_for_selector("[role='combobox'][aria-haspopup='listbox']", timeout=30000)
            page.wait_for_timeout(2000)

            page.locator("[role='combobox'][aria-haspopup='listbox']").first.click()
            page.wait_for_timeout(1000)
            page.wait_for_selector("input[placeholder='Search for a business asset']", timeout=15000)
            page.get_by_placeholder("Search for a business asset").fill(config.business_search_term)
            page.wait_for_timeout(2000)
            self._select_business_asset_option(page, config)
            page.wait_for_timeout(1500)

            page.locator("[role='combobox'][aria-haspopup='listbox']").first.click()
            page.wait_for_timeout(500)
            self._click_page_safe_area(page)
            page.wait_for_timeout(1000)

            self._click_create_post(page)
            self._configure_target_pages(page, request, config)
            self._upload_files(page, [asset.asset_url for asset in campaign_data.assets if asset.asset_url])
            self._fill_caption(page, campaign_data.primary_text)
            self._enable_schedule(page)
            self._set_schedule(page, campaign_data)
            self._wait_for_schedule_button_enabled(page)
            page.get_by_role("button", name="Schedule").click()
            page.wait_for_timeout(3000)

            return PublishResult(
                success=True,
                flow_name="meta_business_suite",
                target_platforms=request.target_platforms,
                message="Post scheduled in Meta Business Suite.",
            )
        finally:
            page.close()

    def _wait_for_manual_login(
        self,
        page,
        *,
        service_name: str,
        ready_selector: str,
        login_url_markers: tuple[str, ...],
        pw_timeout,
    ) -> None:
        log_message(f"Waiting for manual {service_name} login")
        page.bring_to_front()
        deadline = time.time() + 300

        while time.time() < deadline:
            if not any(marker in page.url.lower() for marker in login_url_markers):
                try:
                    page.wait_for_selector(ready_selector, timeout=3000)
                    log_message(f"{service_name} login completed")
                    return
                except pw_timeout:
                    pass
            page.wait_for_timeout(2000)

        raise RuntimeError(f"{service_name} login was not completed in time.")

    def _click_page_safe_area(self, page) -> None:
        viewport = page.viewport_size or {}
        width = viewport.get("width") or page.evaluate("() => window.innerWidth")
        height = viewport.get("height") or page.evaluate("() => window.innerHeight")
        page.mouse.click(max(int(width) - 40, 20), max(int(height) - 40, 20))

    def _select_business_asset_option(self, page, config: MetaBusinessSuiteConfig) -> None:
        search_terms = [
            term.strip()
            for term in [config.target_option_text, config.facebook_page, config.instagram_page]
            if term and term.strip()
        ]

        candidates = page.locator("[role='gridcell']")
        count = candidates.count()
        log_message(f"Scanning {count} business asset rows")

        for index in range(count):
            candidate = candidates.nth(index)
            try:
                candidate_text = " ".join(candidate.all_inner_texts()).strip()
            except Exception:
                continue

            if not candidate_text:
                continue

            normalized_text = re.sub(r"\s+", " ", candidate_text).lower()
            if search_terms and search_terms[0].lower().replace(",", " ") in normalized_text.replace(",", " "):
                candidate.click()
                return

            if config.facebook_page and config.instagram_page:
                if config.facebook_page.lower() in normalized_text and config.instagram_page.lower() in normalized_text:
                    candidate.click()
                    return

        raise RuntimeError("Could not find the requested business asset row.")

    def _click_create_post(self, page) -> None:
        page.wait_for_selector("text=/Create\\s*Post/i", timeout=15000)
        page.wait_for_timeout(1000)

        create_post_locators = [
            page.get_by_role("button", name=re.compile(r"^Create\s*Post$", re.I)),
            page.get_by_role("link", name=re.compile(r"^Create\s*Post$", re.I)),
            page.locator("a[href*='/composer/'][href*='create_post']"),
            page.locator("a:has-text('Create Post'), [role='button']:has-text('Create Post')"),
        ]
        for locator in create_post_locators:
            try:
                if locator.count() > 0:
                    locator.first.click(timeout=5000)
                    page.wait_for_timeout(2000)
                    page.keyboard.press("Escape")
                    page.wait_for_timeout(300)
                    self._click_page_safe_area(page)
                    page.wait_for_timeout(500)
                    return
            except Exception:
                continue

        raise RuntimeError("Unable to find or click Create Post.")

    def _configure_target_pages(self, page, request: OrchestrationRequest, config: MetaBusinessSuiteConfig) -> None:
        page.wait_for_selector("text=Post to", timeout=15000)
        page.wait_for_timeout(1000)

        dropdown = page.locator("[role='combobox'][aria-haspopup='listbox']").filter(
            has_text=config.instagram_page or config.facebook_page
        )
        dropdown.first.click()
        page.wait_for_timeout(1000)

        desired_names: list[str] = []
        if SocialPlatform.FACEBOOK in request.target_platforms and config.facebook_page:
            desired_names.append(config.facebook_page)
        if SocialPlatform.INSTAGRAM in request.target_platforms and config.instagram_page:
            desired_names.append(config.instagram_page)

        selected_options = page.locator("[role='option'][aria-selected='true']")
        for index in range(selected_options.count()):
            option = selected_options.nth(index)
            text = option.inner_text().strip()
            if desired_names and text not in desired_names:
                option.click()
                page.wait_for_timeout(300)

        for desired_name in desired_names:
            option = page.locator("[role='option']").filter(has_text=desired_name)
            try:
                if option.count() > 0 and option.first.get_attribute("aria-selected") != "true":
                    option.first.click()
                    page.wait_for_timeout(300)
            except Exception:
                continue

        page.keyboard.press("Escape")
        page.wait_for_timeout(500)

    def _upload_files(self, page, file_paths: list[str]) -> None:
        if not file_paths:
            return

        add_control_candidates = [
            page.get_by_role("button", name=re.compile(r"^Add\s*photo\s*/\s*video$", re.I)),
            page.get_by_role("button", name=re.compile(r"^Add\s*Photo$", re.I)),
            page.locator("[aria-label*='Select adding photos' i] [role='button']"),
            page.locator("[role='button']:has-text('Add Photo')"),
        ]

        for control in add_control_candidates:
            try:
                if control.count() == 0:
                    continue
                with page.expect_file_chooser(timeout=5000) as chooser_info:
                    control.first.click(timeout=5000)
                chooser_info.value.set_files(file_paths)
                return
            except Exception:
                continue

        inputs = page.locator("input[type='file']")
        if inputs.count() > 0:
            inputs.last.set_input_files(file_paths)
            return

        raise RuntimeError("Could not find a working upload control.")

    def _fill_caption(self, page, text: str) -> None:
        caption_box = page.locator("[contenteditable='true'][role='combobox']")
        caption_box.wait_for(timeout=10000)
        caption_box.click()
        caption_box.fill(text)
        page.wait_for_timeout(500)

    def _enable_schedule(self, page) -> None:
        toggle = page.get_by_role("switch", name="Set date and time")
        toggle.wait_for(timeout=10000)
        if toggle.get_attribute("aria-checked") == "false":
            toggle.click()
            page.wait_for_timeout(1000)

    def _set_schedule(self, page, campaign_data: CampaignData) -> None:
        post_date_utc = str(campaign_data.metadata.get("post_date_utc", ""))
        post_date_local = str(campaign_data.metadata.get("post_date_local", ""))
        schedule_dt = self._get_effective_schedule_datetime(post_date_utc, post_date_local)
        if schedule_dt is None:
            return

        date_str = schedule_dt.strftime("%d/%m/%Y")
        hour = str(schedule_dt.hour).zfill(2)
        minute = str(schedule_dt.minute).zfill(2)

        date_input = page.get_by_role("textbox", name="Date picker")
        date_input.wait_for(timeout=10000)
        date_input.click()
        date_input.press("Control+A")
        date_input.fill(date_str)
        date_input.press("Tab")
        page.wait_for_timeout(500)

        hours_input = page.get_by_role("spinbutton", name="hours")
        hours_input.wait_for(timeout=10000)
        hours_input.click()
        hours_input.press("Control+A")
        hours_input.fill(hour)
        hours_input.press("Tab")
        page.wait_for_timeout(300)

        minutes_input = page.get_by_role("spinbutton", name="minutes")
        minutes_input.wait_for(timeout=10000)
        minutes_input.click()
        minutes_input.press("Control+A")
        minutes_input.fill(minute)
        minutes_input.press("Tab")
        page.wait_for_timeout(300)

    def _wait_for_schedule_button_enabled(self, page, timeout_ms: int = 120000) -> None:
        schedule_btn = page.get_by_role("button", name="Schedule")
        schedule_btn.wait_for(timeout=10000)
        deadline = time.time() + (timeout_ms / 1000)

        while time.time() < deadline:
            aria_disabled = schedule_btn.get_attribute("aria-disabled")
            if aria_disabled not in {"true", "True"}:
                return
            page.wait_for_timeout(1000)

        raise RuntimeError("Schedule button did not become enabled in time.")

    def _resolve_schedule_datetime(self, post_date_utc: str, post_date_local: str) -> datetime | None:
        candidates = [("local", post_date_local), ("utc", post_date_utc)]
        pattern = re.compile(
            r"(?P<date>\w+ \d{1,2}, \d{4}) @(?P<hour>\d{1,2}):(?P<minute>\d{2}) (?P<ampm>AM|PM)"
            r"(?: \((?P<tz>[^)]+)\))?"
            r"(?: (?P<offset>[+-]\d{2}:\d{2}))?"
        )

        for label, raw_value in candidates:
            if not raw_value:
                continue
            try:
                match = pattern.search(raw_value)
                if not match:
                    continue
                naive_dt = datetime.strptime(
                    f"{match.group('date')} {match.group('hour')}:{match.group('minute')} {match.group('ampm')}",
                    "%b %d, %Y %I:%M %p",
                )
                tz_name = match.group("tz")
                offset = match.group("offset")
                if tz_name:
                    try:
                        return naive_dt.replace(tzinfo=ZoneInfo(tz_name))
                    except ZoneInfoNotFoundError:
                        return naive_dt.replace(tzinfo=datetime.now().astimezone().tzinfo)
                if offset:
                    return datetime.fromisoformat(f"{naive_dt.strftime('%Y-%m-%dT%H:%M:%S')}{offset}")
                return naive_dt.replace(tzinfo=datetime.now().astimezone().tzinfo)
            except Exception as exc:
                log_message(f"Could not parse {label} schedule date '{raw_value}': {exc}")
        return None

    def _get_effective_schedule_datetime(self, post_date_utc: str, post_date_local: str) -> datetime | None:
        schedule_dt = self._resolve_schedule_datetime(post_date_utc, post_date_local)
        if schedule_dt is None:
            return None
        now = datetime.now(schedule_dt.tzinfo)
        if schedule_dt < now:
            return (now + timedelta(days=7)).replace(second=0, microsecond=0)
        return schedule_dt
