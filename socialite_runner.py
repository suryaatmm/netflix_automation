from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from ads_automation.bootstrap import build_data_service, build_orchestrator
from ads_automation.core.enums import FlowType, SocialPlatform
from ads_automation.core.models import OrchestrationRequest


def _parse_platforms(raw_value: str) -> list[SocialPlatform]:
    parts = [part.strip().lower() for part in raw_value.split(",") if part.strip()]
    if not parts:
        raise ValueError("At least one target platform is required.")
    return [SocialPlatform(part) for part in parts]


def _build_request(args: argparse.Namespace) -> OrchestrationRequest:
    return OrchestrationRequest(
        socialite_url=args.socialite_url,
        source_platform=SocialPlatform(args.source_platform),
        target_flow=FlowType(args.target_flow),
        target_platforms=_parse_platforms(args.target_platforms),
        download_dir=args.download_dir,
        browser_profile_dir=args.browser_profile_dir,
    )


def _campaign_to_dict(campaign_data) -> dict:
    return {
        "campaign_name": campaign_data.campaign_name,
        "primary_text": campaign_data.primary_text,
        "headline": campaign_data.headline,
        "call_to_action": campaign_data.call_to_action,
        "destination_url": campaign_data.destination_url,
        "assets": [asdict(asset) for asset in campaign_data.assets],
        "metadata": campaign_data.metadata,
    }


def run_preview(args: argparse.Namespace) -> int:
    request = _build_request(args)
    data_service = build_data_service()
    campaign_data = data_service.get_campaign_data(request)
    print(json.dumps(_campaign_to_dict(campaign_data), indent=2, default=str))
    return 0


def run_orchestrator(args: argparse.Namespace) -> int:
    request = _build_request(args)
    orchestrator = build_orchestrator()
    result = orchestrator.run(request)
    print(
        json.dumps(
            {
                "success": result.success,
                "flow_name": result.flow_name,
                "target_platforms": [platform.value for platform in result.target_platforms],
                "external_ids": result.external_ids,
                "message": result.message,
            },
            indent=2,
        )
    )
    return 0 if result.success else 1


def open_login_browser(args: argparse.Namespace) -> int:
    from ads_automation.services.socialite.client import SocialiteClient

    client = SocialiteClient()
    process = client.open_login_browser(
        browser_profile_dir=args.browser_profile_dir,
        extra_urls=args.extra_url,
    )
    print(
        json.dumps(
            {
                "success": True,
                "message": "Login browser opened.",
                "pid": process.pid,
            },
            indent=2,
        )
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Terminal runner for Socialite extraction and ads orchestration."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    login_parser = subparsers.add_parser(
        "open-login",
        help="Open Chrome with the persistent automation profile for manual login.",
    )
    login_parser.add_argument(
        "--browser-profile-dir",
        default="",
        help="Optional override for the persistent browser profile directory.",
    )
    login_parser.add_argument(
        "--extra-url",
        action="append",
        default=["https://business.facebook.com/latest/"],
        help="Additional URL to open alongside Socialite. Can be passed multiple times.",
    )
    login_parser.set_defaults(func=open_login_browser)

    for name, help_text in [
        ("preview", "Scrape Socialite data and download assets without publishing."),
        ("run", "Scrape Socialite data and execute the orchestrator flow."),
    ]:
        subparser = subparsers.add_parser(name, help=help_text)
        subparser.add_argument("--socialite-url", required=True, help="Full Socialite post URL.")
        subparser.add_argument(
            "--source-platform",
            default=SocialPlatform.INSTAGRAM.value,
            choices=[platform.value for platform in SocialPlatform],
            help="Platform value present in the Socialite post.",
        )
        subparser.add_argument(
            "--target-flow",
            default=FlowType.META_BUSINESS_SUITE.value,
            choices=[flow.value for flow in FlowType],
            help="Flow the orchestrator should call.",
        )
        subparser.add_argument(
            "--target-platforms",
            default="facebook,instagram",
            help="Comma-separated target platforms such as facebook,instagram.",
        )
        subparser.add_argument(
            "--download-dir",
            default="~/Downloads/netflix_assets",
            help="Folder where Socialite assets should be downloaded.",
        )
        subparser.add_argument(
            "--browser-profile-dir",
            default="",
            help="Optional override for the persistent browser profile directory.",
        )
        subparser.set_defaults(func=run_preview if name == "preview" else run_orchestrator)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    try:
        return args.func(args)
    except Exception as exc:
        print(
            json.dumps(
                {
                    "success": False,
                    "message": str(exc),
                },
                indent=2,
            )
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
