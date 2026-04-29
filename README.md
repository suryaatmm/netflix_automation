# Netflix Ads Automation

Scalable Python automation project for:

- receiving Socialite-driven jobs through an orchestrator
- scraping Socialite post details and downloading assets with Playwright
- routing campaign payloads into pluggable publish flows
- packaging a desktop launcher into a shareable app or executable

## What is implemented

### Core orchestration

- `AdsOrchestrator` coordinates the end-to-end workflow
- `FlowRegistry` maps flow types to concrete flow classes
- flow packages exist for:
  - Meta Business Suite
  - Sprinklr
  - Native Facebook
  - Native Instagram

### Socialite data pipeline

- `SocialiteClient` launches a persistent Chrome profile
- the client logs into Socialite if needed
- it reads the post drawer details tab
- it downloads all Socialite assets from the assets tab
- the processor normalizes scraped data into `CampaignData`

### Desktop launcher

- polished Tkinter launcher at `app/netflix_automation_launcher.py`
- actions for:
  - opening the login browser
  - previewing Socialite extraction
  - running the orchestrator
- live activity log and formatted result snapshot

## Project structure

```text
Netflix automation/
├── app/
│   ├── netflix_automation_launcher.py
│   └── netflix_automation_launcher.spec
├── scripts/
│   ├── build_desktop.bat
│   └── build_desktop.sh
├── src/
│   └── ads_automation/
│       ├── bootstrap.py
│       ├── core/
│       ├── desktop/
│       ├── flows/
│       └── services/
└── pyproject.toml
```

## Run locally

Install dependencies first:

```bash
python3 -m pip install -e .
python3 -m playwright install chromium
```

Run the desktop launcher:

```bash
PYTHONPATH=src python3 app/netflix_automation_launcher.py
```

Run the sample entrypoint:

```bash
PYTHONPATH=src python3 -m ads_automation.main
```

Run the terminal Socialite runner:

```bash
python3 socialite_runner.py open-login
python3 socialite_runner.py preview --socialite-url "https://socialite.prod.netflixstudios.com/..."
python3 socialite_runner.py run --socialite-url "https://socialite.prod.netflixstudios.com/..."
```

## Build the desktop app

macOS or Linux:

```bash
./scripts/build_desktop.sh
```

Windows:

```bat
scripts\build_desktop.bat
```

## Important packaging note

PyInstaller builds for the current operating system.

- build on macOS to get a `.app`
- build on Windows to get a `.exe`

So the repo now includes the files needed for `.exe` creation, but the actual Windows executable must be built on a Windows machine.

## Next logical implementation steps

1. Add real Meta Business Suite posting logic into the MBS flow.
2. Expand Sprinklr into Facebook, Instagram, TikTok, and Threads handlers.
3. Add OpenAI enrichment or structured extraction on top of scraped Socialite fields.
4. Add API or queue-based input on top of the orchestrator.
