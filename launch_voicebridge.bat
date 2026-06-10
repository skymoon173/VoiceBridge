@echo off
setlocal
cd /d "%~dp0"
title VoiceBridge
if not exist ".venv\Scripts\python.exe" (
  echo VoiceBridge is not installed. Run setup.bat first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" voicebridge.py
if errorlevel 1 (
  echo.
  echo VoiceBridge stopped with an error.
  pause
)
