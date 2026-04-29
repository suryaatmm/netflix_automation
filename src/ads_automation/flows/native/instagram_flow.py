from ads_automation.core.models import CampaignData, OrchestrationRequest, PublishResult
from ads_automation.flows.base import BaseFlow


class NativeInstagramFlow(BaseFlow):
    """Publishes campaigns through Instagram's native website flow."""

    flow_name = "native_instagram"

    def execute(
        self,
        request: OrchestrationRequest,
        campaign_data: CampaignData,
    ) -> PublishResult:
        # TODO: Implement Instagram-native Playwright automation.
        return PublishResult(
            success=True,
            flow_name=self.flow_name,
            target_platforms=request.target_platforms,
            message="Native Instagram flow skeleton executed.",
        )
