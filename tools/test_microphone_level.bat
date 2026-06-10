@echo off
cd /d "%~dp0"
title VoiceBridge Microphone Level Test
"..\.venv\Scripts\python.exe" "test_microphone_level.py"
echo.
pause
