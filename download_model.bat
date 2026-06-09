@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\modelscope.exe" (
  echo VoiceBridge 尚未安装，请先双击 setup.bat
  pause
  exit /b 1
)

echo 正在下载 Whisper small 模型，网络中断后可重新运行以继续下载...
".venv\Scripts\modelscope.exe" download --model Systran/faster-whisper-small --local_dir "%USERPROFILE%\.cache\voicebridge\models\small" --max-workers 4
if errorlevel 1 (
  echo.
  echo 下载未完成，请检查网络后重新双击 download_model.bat。
  pause
  exit /b 1
)

echo.
echo 模型下载完成。
pause
