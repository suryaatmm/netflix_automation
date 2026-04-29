from abc import ABC, abstractmethod

from ads_automation.core.models import CampaignData, OrchestrationRequest, PublishResult


class Flow(ABC):
    """Contract for any publish flow orchestrated by the system."""

    @abstractmethod
    def execute(
        self,
        request: OrchestrationRequest,
        campaign_data: CampaignData,
    ) -> PublishResult:
        """Publish a campaign through a target platform flow."""


class DataService(ABC):
    """Contract for collecting and validating campaign data."""

    @abstractmethod
    def get_campaign_data(
        self,
        request: OrchestrationRequest,
    ) -> CampaignData:
        """Fetch, process, and validate campaign data from Socialite."""
