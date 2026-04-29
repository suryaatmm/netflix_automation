from ads_automation.core.enums import FlowType
from ads_automation.core.interfaces import Flow


class FlowRegistry:
    """Central registry for all current and future orchestrator flows."""

    def __init__(self) -> None:
        self._flows: dict[FlowType, Flow] = {}

    def register(self, flow_type: FlowType, flow: Flow) -> None:
        self._flows[flow_type] = flow

    def get(self, flow_type: FlowType) -> Flow:
        try:
            return self._flows[flow_type]
        except KeyError as exc:
            raise ValueError(f"No flow registered for: {flow_type.value}") from exc
