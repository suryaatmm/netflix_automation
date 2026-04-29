from __future__ import annotations

import traceback
from pathlib import Path

from ads_automation.desktop.launcher import main


def _startup_log_path() -> Path:
    return Path.home() / "netflix_ads_automation_startup.log"


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except Exception:
        _startup_log_path().write_text(traceback.format_exc(), encoding="utf-8")
        raise
