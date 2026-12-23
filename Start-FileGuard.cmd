@echo off
cd /d "%~dp0"
echo FileGuard - Keep this window open. Press Ctrl+C to stop.
python app.py
if errorlevel 1 pause
