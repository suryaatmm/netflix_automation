#!/usr/bin/env bash
# Build the Netflix Ads Automation Studio desktop app
# Usage: ./scripts/build_desktop.sh

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHON_BIN="$ROOT_DIR/venv/bin/python"

cd "$ROOT_DIR"

echo "=========================================="
echo "🔨 Building Netflix Ads Automation Studio"
echo "=========================================="
echo ""

if [[ ! -x "$PYTHON_BIN" ]]; then
  PYTHON_BIN="python3"
fi

"$PYTHON_BIN" -m PyInstaller app/netflix_automation_launcher.spec --noconfirm

echo ""
echo "=========================================="
echo "✅ Build completed successfully!"
echo "=========================================="
echo ""
echo "📦 App location:"
echo "  $ROOT_DIR/dist/Netflix Ads Automation Studio.app"
echo ""
echo "💡 To run the app:"
echo "  open \"$ROOT_DIR/dist/Netflix Ads Automation Studio.app\""
