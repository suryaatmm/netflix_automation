# Desktop App Development Guide

This document explains how to run and develop the Netflix Ads Automation Studio as a desktop application.

## Quick Start

### Option 1: Using Make (Recommended)

```bash
# Run in development mode (fastest for development)
make dev

# Run with auto-restart when you change code
make dev-watch

# Build the final packaged app
make build

# Build and test the packaged app
make build-run
```

### Option 2: Direct Python Commands

```bash
# Run in development mode
python3 run_desktop_app.py dev

# Run with auto-restart on code changes
python3 run_desktop_app.py dev --watch

# Build the final app
python3 run_desktop_app.py build

# Build and run
python3 run_desktop_app.py build --run
```

### Option 3: Using Shell Scripts

```bash
# Build the app
./scripts/build_desktop.sh

# Run the built app (macOS)
open "dist/Netflix Ads Automation Studio/Netflix Ads Automation Studio.app"
```

---

## Development Workflow

### 🚀 For Active Development

Use **development mode** when you're actively coding:

```bash
make dev-watch
```

This will:
- Run the app directly from source code
- Watch for any Python file changes
- Auto-restart the app when you save changes
- Show you changes **instantly** without rebuilding

**Benefits:**
- ⚡ Instant feedback on your changes
- 🔄 No compilation/packaging needed
- 💨 Much faster iteration

### 📦 For Final Testing

Use **build mode** when you're ready to test the packaged version:

```bash
make build-run
```

This will:
- Package the entire app using PyInstaller
- Create a standalone `.app` bundle
- Run the packaged version to verify it works
- Generate a distributable application

**Output:** `dist/Netflix Ads Automation Studio/Netflix Ads Automation Studio.app`

---

## Directory Structure

```
netflix-automation/
├── run_desktop_app.py       ← Main runner/builder script
├── Makefile                 ← Convenient command shortcuts
├── app/
│   ├── netflix_automation_launcher.py
│   └── netflix_automation_launcher.spec  ← PyInstaller config
├── scripts/
│   └── build_desktop.sh     ← Build shell script
├── src/
│   └── ads_automation/
│       ├── desktop/launcher.py  ← Tkinter GUI
│       ├── core/                ← Core models & logic
│       ├── flows/               ← Automation flows
│       └── services/            ← External integrations
└── dist/                    ← Built app (after running build)
```

---

## Common Workflow Examples

### Example 1: Quick UI Tweak

```bash
# 1. Make changes to the GUI
# Edit: src/ads_automation/desktop/launcher.py

# 2. Run with auto-watch to test immediately
make dev-watch

# 3. Changes appear automatically when you save!
```

### Example 2: Test a New Automation Flow

```bash
# 1. Add new flow code
# Edit: src/ads_automation/flows/...

# 2. Update the launcher UI to use it
# Edit: src/ads_automation/desktop/launcher.py

# 3. Test in development mode
make dev-watch

# 4. Once working, build for final testing
make build-run
```

### Example 3: Release a New Version

```bash
# 1. Make sure everything works in dev mode
make dev-watch
# ... test the app ...

# 2. Build the final package
make build

# 3. Test the packaged version
make run

# 4. Distribute dist/Netflix Ads Automation Studio/Netflix Ads Automation Studio.app
```

---

## Troubleshooting

### "App won't start in dev mode"

1. Check Python installation: `python3 --version` (should be 3.8+)
2. Ensure dependencies are installed: `pip3 install -r requirements.txt` (if exists)
3. Check PYTHONPATH: The script automatically sets it to include `src/` directory

### "Auto-watch not restarting"

1. Make sure you're saving files (not just editing)
2. Try restarting with `Ctrl+C` and running again
3. The watcher checks once per second, so there may be a small delay

### "Built app won't run"

1. Make sure PyInstaller is installed: `pip3 install pyinstaller`
2. Check for any missing imports in the spec file: `app/netflix_automation_launcher.spec`
3. Run `make clean` to remove old build artifacts, then `make build` again

### "Permission denied" on build_desktop.sh

```bash
chmod +x scripts/build_desktop.sh
./scripts/build_desktop.sh
```

---

## Key Files

| File | Purpose |
|------|---------|
| `run_desktop_app.py` | Main development runner with dev/watch/build modes |
| `Makefile` | Quick command shortcuts |
| `scripts/build_desktop.sh` | Shell script alternative for building |
| `app/netflix_automation_launcher.spec` | PyInstaller configuration |
| `app/netflix_automation_launcher.py` | Entry point for the packaged app |
| `src/ads_automation/desktop/launcher.py` | Tkinter GUI implementation |

---

## Development Tips

1. **Use `make dev-watch` for 90% of development** - It's the fastest way to iterate
2. **Test with `make build` occasionally** - To catch packaging issues early
3. **Keep the spec file updated** - If you add new dependencies or modules
4. **Use PYTHONPATH** - Both dev and build modes handle this automatically

---

## Next Steps

- 🎨 Customize the GUI in `src/ads_automation/desktop/launcher.py`
- 🔧 Add new flows in `src/ads_automation/flows/`
- 📝 Update the build spec if adding new dependencies
- 🚀 Share the packaged app from `dist/` folder

Enjoy building! 🎉
