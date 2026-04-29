from ads_automation.core.models import CampaignData


class CampaignDataValidator:
    """Applies business validation rules before any publish flow runs."""

    def validate(self, campaign_data: CampaignData) -> CampaignData:
        if not campaign_data.primary_text and not campaign_data.assets:
            raise ValueError("Campaign data must include either ad copy or at least one asset.")

        if not campaign_data.destination_url:
            campaign_data.destination_url = campaign_data.metadata.get("raw_payload", {}).get(
                "socialite_url",
                "",
            )

        return campaign_data
