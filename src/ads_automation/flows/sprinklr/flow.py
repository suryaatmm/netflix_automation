from ads_automation.core.models import CampaignData, OrchestrationRequest, PublishResult
from ads_automation.flows.base import BaseFlow


class SprinklrFlow(BaseFlow):
    """
    Publishes campaign data through Sprinklr.

    This flow is intentionally generic so new target platforms like
    TikTok and Threads can be added without changing orchestrator logic.
    """

    flow_name = "sprinklr"

    def execute(
        self,
        request: OrchestrationRequest,
        campaign_data: CampaignData,
    ) -> PublishResult:
        # TODO: Implement Sprinklr automation and platform routing.
        return PublishResult(
            success=True,
            flow_name=self.flow_name,
            target_platforms=request.target_platforms,
            message="Sprinklr flow skeleton executed.",
        )
