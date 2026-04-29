from ads_automation.core.interfaces import DataService
from ads_automation.core.models import CampaignData, OrchestrationRequest
from ads_automation.services.socialite.client import SocialiteClient
from ads_automation.services.socialite.processor import OpenAIDataProcessor
from ads_automation.services.socialite.validator import CampaignDataValidator


class SocialiteDataService(DataService):
    """
    Fetches Socialite data, processes it through an LLM pipeline,
    and validates the final campaign payload for the orchestrator.
    """

    def __init__(
        self,
        client: SocialiteClient,
        processor: OpenAIDataProcessor,
        validator: CampaignDataValidator,
    ) -> None:
        self._client = client
        self._processor = processor
        self._validator = validator

    def get_campaign_data(
        self,
        request: OrchestrationRequest,
    ) -> CampaignData:
        raw_payload = self._client.fetch_raw_payload(
            socialite_url=request.socialite_url,
            source_platform=request.source_platform.value,
            download_dir=request.download_dir,
            browser_profile_dir=request.browser_profile_dir,
        )
        campaign_data = self._processor.build_campaign_data(raw_payload)
        return self._validator.validate(campaign_data)
