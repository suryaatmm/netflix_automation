from ads_automation.core.interfaces import DataService
from ads_automation.core.models import OrchestrationRequest, PublishResult
from ads_automation.core.registry import FlowRegistry


class AdsOrchestrator:
    """
    Coordinates the full end-to-end ad publishing lifecycle.

    Responsibilities:
    - Receive the request input.
    - Fetch and validate campaign data from Socialite.
    - Resolve the correct publishing flow.
    - Execute the flow and return a unified result.
    """

    def __init__(self, data_service: DataService, flow_registry: FlowRegistry) -> None:
        self._data_service = data_service
        self._flow_registry = flow_registry

    def run(self, request: OrchestrationRequest) -> PublishResult:
        campaign_data = self._data_service.get_campaign_data(request)
        flow = self._flow_registry.get(request.target_flow)
        return flow.execute(request=request, campaign_data=campaign_data)
