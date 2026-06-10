@echo off
cd /d "%~dp0.."
title VoiceBridge Model Downloader
".venv\Scripts\python.exe" "src\download_model.py"
if errorlevel 1 pause
