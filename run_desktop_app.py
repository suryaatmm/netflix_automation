#!/usr/bin/env python3
"""
Desktop App Runner & Builder
Unified script to run the Netflix Ads Automation Studio in development or production mode.

Usage:
    # Run in development mode (hot reload on code changes)
    python run_desktop_app.py dev
    
    # Run in development mode with auto-restart on changes
    python run_desktop_app.py dev --watch
    
    # Build the final desktop app
    python run_desktop_app.py build
    
    # Build and run the packaged app
    python run_desktop_app.py build --run
"""

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import NoReturn


class DesktopAppRunner:
    def __init__(self):
        self.project_root = Path(__file__).resolve().parent
        self.app_dir = self.project_root / "app"
        self.src_dir = self.project_root / "src"
        self.dist_dir = self.project_root / "dist"
        self.spec_file = self.app_dir / "netflix_automation_launcher.spec"
        self.launcher_file = self.app_dir / "netflix_automation_launcher.py"
        self.bundle_app_path = self.dist_dir / "Netflix Ads Automation Studio.app"
        self.folder_app_path = self.dist_dir / "Netflix Ads Automation Studio"
        self.folder_binary_path = self.folder_app_path / "Netflix Ads Automation Studio"
        self.venv_python = self.project_root / "venv" / "bin" / "python"

    def _python_executable(self) -> str:
        if self.venv_python.exists():
            return str(self.venv_python)
        return sys.executable

    def run_dev(self, watch: bool = False) -> NoReturn:
        """Run the app in development mode."""
        print("=" * 70)
        print("🚀 Netflix Ads Automation Studio - Development Mode")
        print("=" * 70)
        print(f"Project Root: {self.project_root}")
        print(f"Source Code: {self.src_dir}")
        
        if watch:
            print("\n📁 Watching for file changes...\n")
            self._run_with_watch()
        else:
            print("\n💡 Tip: Use '--watch' flag to auto-restart on code changes")
            print("   python run_desktop_app.py dev --watch\n")
            self._run_app()

    def _run_app(self) -> None:
        """Run the application directly."""
        try:
            # Set PYTHONPATH to include src directory
            env = {}
            env.update(__import__('os').environ)
            env['PYTHONPATH'] = str(self.src_dir)
            
            cmd = [
                self._python_executable(),
                str(self.src_dir / "ads_automation" / "desktop" / "launcher.py")
            ]
            
            result = subprocess.run(
                cmd,
                cwd=str(self.project_root),
                env=env,
            )
            sys.exit(result.returncode)
        except KeyboardInterrupt:
            print("\n\n👋 App stopped.")
            sys.exit(0)

    def _run_with_watch(self) -> NoReturn:
        """Run the app with auto-restart on file changes."""
        import hashlib
        
        def get_file_hash(file_path: Path) -> str:
            """Calculate hash of file content."""
            if not file_path.is_file():
                return ""
            try:
                return hashlib.md5(file_path.read_bytes()).hexdigest()
            except Exception:
                return ""

        def get_source_hash() -> str:
            """Calculate combined hash of all source files."""
            hashes = []
            for py_file in self.src_dir.rglob("*.py"):
                hashes.append(get_file_hash(py_file))
            return "".join(hashes)

        last_hash = get_source_hash()
        process = None
        restart_delay = 0.5

        print("Press Ctrl+C to stop watching.\n")

        try:
            while True:
                # Check for file changes
                current_hash = get_source_hash()
                
                if current_hash != last_hash:
                    if process and process.poll() is None:
                        print("\n🔄 Files changed, restarting app...")
                        process.terminate()
                        try:
                            process.wait(timeout=3)
                        except subprocess.TimeoutExpired:
                            process.kill()
                    
                    last_hash = current_hash
                    time.sleep(restart_delay)  # Brief delay before restart
                    
                    print("🚀 Restarting app...\n")
                    env = {}
                    env.update(__import__('os').environ)
                    env['PYTHONPATH'] = str(self.src_dir)
                    
                    process = subprocess.Popen(
                        [
                            self._python_executable(),
                            str(self.src_dir / "ads_automation" / "desktop" / "launcher.py")
                        ],
                        cwd=str(self.project_root),
                        env=env,
                    )
                
                # Check if process is still running
                if process and process.poll() is not None:
                    print(f"\n⚠️  App exited with code {process.returncode}")
                    print("Waiting for file changes to restart...\n")
                    process = None
                
                time.sleep(1)  # Check for changes every second

        except KeyboardInterrupt:
            if process and process.poll() is None:
                print("\n\nStopping app...")
                process.terminate()
                try:
                    process.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    process.kill()
            print("👋 Watcher stopped.")
            sys.exit(0)

    def build(self, run_after: bool = False) -> None:
        """Build the desktop app using PyInstaller."""
        print("=" * 70)
        print("🔨 Building Netflix Ads Automation Studio")
        print("=" * 70)
        print(f"Spec File: {self.spec_file}")
        print(f"Output Directory: {self.dist_dir}\n")

        if not self.spec_file.exists():
            print(f"❌ Error: Spec file not found at {self.spec_file}")
            sys.exit(1)

        try:
            cmd = [
                self._python_executable(),
                "-m",
                "PyInstaller",
                str(self.spec_file),
                "--noconfirm"
            ]
            
            print("Running PyInstaller...\n")
            result = subprocess.run(cmd, cwd=str(self.project_root))
            
            if result.returncode == 0:
                print("\n" + "=" * 70)
                print("✅ Build successful!")
                print("=" * 70)
                app_path = self._resolve_built_artifact()
                if app_path is not None:
                    print(f"📦 App location: {app_path}")
                    if run_after:
                        print("\n🚀 Launching app...\n")
                        self._run_built_app(app_path)
                else:
                    print(f"⚠️  Expected app not found in {self.dist_dir}")
                    print(f"Check {self.dist_dir} for the built application")
            else:
                print("\n❌ Build failed!")
                sys.exit(1)

        except subprocess.CalledProcessError as e:
            print(f"\n❌ Build error: {e}")
            sys.exit(1)
        except KeyboardInterrupt:
            print("\n\n👋 Build cancelled.")
            sys.exit(0)

    def _resolve_built_artifact(self) -> Path | None:
        if sys.platform == "darwin" and self.bundle_app_path.exists():
            return self.bundle_app_path
        if self.folder_binary_path.exists():
            return self.folder_binary_path
        if self.folder_app_path.exists():
            return self.folder_app_path
        return None

    def _run_built_app(self, app_path: Path) -> None:
        """Run the built application."""
        try:
            if sys.platform == "darwin" and app_path.suffix == ".app":
                subprocess.run(["open", str(app_path)], check=False)
                startup_log = Path.home() / "netflix_ads_automation_startup.log"
                print(f"💡 If the app fails to open, check: {startup_log}")
                return

            subprocess.run([str(app_path)], check=False)
        except KeyboardInterrupt:
            print("\n\n👋 App stopped.")
        except Exception as e:
            print(f"Error launching app: {e}")
            sys.exit(1)


def main():
    parser = argparse.ArgumentParser(
        description="Netflix Ads Automation Studio - Development Runner & Builder",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run in development mode
  python run_desktop_app.py dev
  
  # Run with auto-restart on code changes
  python run_desktop_app.py dev --watch
  
  # Build the production app
  python run_desktop_app.py build
  
  # Build and run the production app
  python run_desktop_app.py build --run
        """
    )

    subparsers = parser.add_subparsers(dest="command", help="Command to run")
    
    # Development mode
    dev_parser = subparsers.add_parser("dev", help="Run in development mode")
    dev_parser.add_argument(
        "--watch",
        action="store_true",
        help="Watch for file changes and auto-restart the app"
    )
    
    # Build mode
    build_parser = subparsers.add_parser("build", help="Build the desktop app")
    build_parser.add_argument(
        "--run",
        action="store_true",
        help="Run the app after building"
    )

    args = parser.parse_args()

    runner = DesktopAppRunner()

    if args.command == "dev":
        runner.run_dev(watch=args.watch)
    elif args.command == "build":
        runner.build(run_after=args.run)
    else:
        # Default to development mode
        parser.print_help()
        print("\n💡 Default: Running in development mode...\n")
        runner.run_dev(watch=False)


if __name__ == "__main__":
    main()
