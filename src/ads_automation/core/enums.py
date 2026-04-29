from enum import Enum


class FlowType(str, Enum):
    META_BUSINESS_SUITE = "meta_business_suite"
    SPRINKLR = "sprinklr"
    NATIVE_FACEBOOK = "native_facebook"
    NATIVE_INSTAGRAM = "native_instagram"


class SocialPlatform(str, Enum):
    FACEBOOK = "facebook"
    INSTAGRAM = "instagram"
    TIKTOK = "tiktok"
    THREADS = "threads"
