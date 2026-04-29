@echo off
setlocal
set ROOT_DIR=%~dp0..
cd /d "%ROOT_DIR%"
python -m PyInstaller app\netflix_automation_launcher.spec --noconfirm
echo Desktop build created in:
echo   %ROOT_DIR%\dist\Netflix Ads Automation Studio\
