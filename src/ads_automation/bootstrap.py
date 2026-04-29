from ads_automation.core.enums import FlowType
from ads_automation.core.orchestrator import AdsOrchestrator
from ads_automation.core.registry import FlowRegistry
from ads_automation.flows.meta_business_suite.flow import MetaBusinessSuiteFlow
from ads_automation.flows.native.facebook_flow import NativeFacebookFlow
from ads_automation.flows.native.instagram_flow import NativeInstagramFlow
from ads_automation.flows.sprinklr.flow import SprinklrFlow
from ads_automation.services.browser.session import BrowserSessionManager
from ads_automation.services.publishers.meta_business_suite import MetaBusinessSuitePublisher
from ads_automation.services.socialite.client import SocialiteClient
from ads_automation.services.socialite.data_service import SocialiteDataService
from ads_automation.services.socialite.processor import OpenAIDataProcessor
from ads_automation.services.socialite.validator import CampaignDataValidator


def build_browser_session() -> BrowserSessionManager:
    return BrowserSessionManager()


def build_data_service(browser_session: BrowserSessionManager | None = None) -> SocialiteDataService:
    client = SocialiteClient(browser_session=browser_session)
    processor = OpenAIDataProcessor()
    validator = CampaignDataValidator()
    return SocialiteDataService(
        client=client,
        processor=processor,
        validator=validator,
    )


def build_orchestrator(browser_session: BrowserSessionManager | None = None) -> AdsOrchestrator:
    if browser_session is None:
        browser_session = build_browser_session()
    data_service = build_data_service(browser_session)
    flow_registry = FlowRegistry()
    flow_registry.register(
        FlowType.META_BUSINESS_SUITE,
        MetaBusinessSuiteFlow(MetaBusinessSuitePublisher(browser_session)),
    )
    flow_registry.register(FlowType.SPRINKLR, SprinklrFlow())
    flow_registry.register(FlowType.NATIVE_FACEBOOK, NativeFacebookFlow())
    flow_registry.register(FlowType.NATIVE_INSTAGRAM, NativeInstagramFlow())

    return AdsOrchestrator(
        data_service=data_service,
        flow_registry=flow_registry,
    )
