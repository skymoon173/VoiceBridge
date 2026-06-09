@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo VoiceBridge 尚未安装，请先双击 setup.bat
  pause
  exit /b 1
)
".venv\Scripts\python.exe" voicebridge.py
if errorlevel 1 pause
