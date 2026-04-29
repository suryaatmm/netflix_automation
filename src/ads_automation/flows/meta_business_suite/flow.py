from ads_automation.core.models import CampaignData, OrchestrationRequest, PublishResult
from ads_automation.flows.base import BaseFlow
from ads_automation.services.publishers.meta_business_suite import MetaBusinessSuitePublisher


class MetaBusinessSuiteFlow(BaseFlow):
    """Publishes campaign data to Meta Business Suite."""

    flow_name = "meta_business_suite"

    def __init__(self, publisher: MetaBusinessSuitePublisher) -> None:
        self._publisher = publisher

    def execute(
        self,
        request: OrchestrationRequest,
        campaign_data: CampaignData,
    ) -> PublishResult:
        return self._publisher.publish(request, campaign_data)
