from ads_automation.core.interfaces import Flow


class BaseFlow(Flow):
    """Shared helpers for flow implementations can live here."""

    flow_name = "base"
