from __future__ import annotations

from pathlib import Path

from ads_automation.core.models import AssetData, CampaignData


class OpenAIDataProcessor:
    """
    Normalizes scraped Socialite payloads into campaign data.

    The class keeps the old name so an OpenAI enrichment step can be introduced
    later without reshaping the orchestrator contract.
    """

    def build_campaign_data(self, raw_payload: dict) -> CampaignData:
        details = raw_payload.get("details", {})
        assets = [
            AssetData(
                asset_id=asset["asset_id"],
                asset_type=asset.get("asset_type", "file"),
                asset_url=asset.get("local_path", ""),
                metadata=asset,
            )
            for asset in raw_payload.get("assets", [])
            if asset.get("status") == "downloaded"
        ]

        campaign_name = (
            details.get("Campaign Name")
            or details.get("Title")
            or details.get("Post Name")
            or self._build_fallback_campaign_name(raw_payload.get("socialite_url", ""))
        )
        headline = details.get("Headline", details.get("Title", ""))
        call_to_action = details.get("Call To Action", details.get("CTA", ""))
        destination_url = (
            details.get("Destination URL")
            or details.get("Landing Page URL")
            or raw_payload.get("socialite_url", "")
        )

        metadata = {
            "source_platform": raw_payload.get("source_platform", ""),
            "socialite_platform": raw_payload.get("platform", ""),
            "post_date_utc": raw_payload.get("post_date_utc", ""),
            "post_date_local": raw_payload.get("post_date_local", ""),
            "download_dir": raw_payload.get("download_dir", ""),
            "scraped_at": raw_payload.get("scraped_at", ""),
            "details": details,
            "downloaded_files": raw_payload.get("downloaded_files", []),
            "raw_payload": raw_payload,
        }

        return CampaignData(
            campaign_name=campaign_name,
            primary_text=raw_payload.get("copy_text", ""),
            headline=headline,
            call_to_action=call_to_action,
            destination_url=destination_url,
            assets=assets,
            metadata=metadata,
        )

    def _build_fallback_campaign_name(self, socialite_url: str) -> str:
        if not socialite_url:
            return "socialite-campaign"
        return Path(socialite_url.rstrip("/")).name or "socialite-campaign"
