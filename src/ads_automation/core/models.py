from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from ads_automation.core.enums import FlowType, SocialPlatform


@dataclass(slots=True)
class OrchestrationRequest:
    socialite_url: str
    source_platform: SocialPlatform
    target_flow: FlowType
    target_platforms: list[SocialPlatform] = field(default_factory=list)
    download_dir: str = "~/Downloads/netflix_assets"
    browser_profile_dir: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class AssetData:
    asset_id: str
    asset_type: str
    asset_url: str
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class CampaignData:
    campaign_name: str
    primary_text: str
    headline: str
    call_to_action: str
    destination_url: str
    assets: list[AssetData] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class PublishResult:
    success: bool
    flow_name: str
    target_platforms: list[SocialPlatform]
    external_ids: dict[str, str] = field(default_factory=dict)
    message: str = ""
