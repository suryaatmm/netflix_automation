from ads_automation.core.models import CampaignData, OrchestrationRequest, PublishResult
from ads_automation.flows.base import BaseFlow


class NativeFacebookFlow(BaseFlow):
    """Publishes campaigns through Facebook's native website flow."""

    flow_name = "native_facebook"

    def execute(
        self,
        request: OrchestrationRequest,
        campaign_data: CampaignData,
    ) -> PublishResult:
        # TODO: Implement Facebook-native Playwright automation.
        return PublishResult(
            success=True,
            flow_name=self.flow_name,
            target_platforms=request.target_platforms,
            message="Native Facebook flow skeleton executed.",
        )
