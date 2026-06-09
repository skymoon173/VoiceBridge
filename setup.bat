@echo off
cd /d "%~dp0"
set "PYTHON=C:\Python\Python312\python.exe"
if not exist "%PYTHON%" set "PYTHON=python"

echo 正在创建 VoiceBridge 独立运行环境...
"%PYTHON%" -m venv .venv
if errorlevel 1 goto :error

echo 正在安装语音识别依赖...
".venv\Scripts\python.exe" -m pip install --upgrade pip --index-url https://pypi.org/simple --timeout 120
".venv\Scripts\python.exe" -m pip install -r requirements.txt --index-url https://pypi.org/simple --timeout 120
if errorlevel 1 goto :error

echo.
echo 安装完成，请双击 run.bat 启动。
pause
exit /b 0

:error
echo.
echo 安装失败，请检查网络后重新运行 setup.bat。
pause
exit /b 1
