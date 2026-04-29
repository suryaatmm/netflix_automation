from ads_automation.bootstrap import build_orchestrator
from ads_automation.core.enums import FlowType, SocialPlatform
from ads_automation.core.models import OrchestrationRequest


def build_sample_request() -> OrchestrationRequest:
    return OrchestrationRequest(
        socialite_url="https://socialite.example/campaign/123",
        source_platform=SocialPlatform.INSTAGRAM,
        target_flow=FlowType.META_BUSINESS_SUITE,
        target_platforms=[SocialPlatform.FACEBOOK, SocialPlatform.INSTAGRAM],
    )


def main() -> None:
    orchestrator = build_orchestrator()
    result = orchestrator.run(build_sample_request())
    print(result)


if __name__ == "__main__":
    main()
