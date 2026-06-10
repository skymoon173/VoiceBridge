@echo off
setlocal
cd /d "%~dp0"
title VoiceBridge Large-v3 Model Downloader
echo Downloading the VoiceBridge large-v3 model. This window will remain open.
echo You may run this file again to continue after interruption.
echo.
".venv\Scripts\python.exe" download_model.py
echo.
if errorlevel 1 (
  echo Download did not complete. Check download_model.log and run again.
) else (
  echo Large-v3 model download completed.
)
pause
