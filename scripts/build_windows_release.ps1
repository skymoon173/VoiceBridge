$ErrorActionPreference = "Stop"

$root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$python = Join-Path $root ".venv\Scripts\python.exe"
$dist = Join-Path $root "dist"
$release = Join-Path $root "release"
$package = Join-Path $root "VoiceBridge-Windows"
$zip = Join-Path $root "VoiceBridge-Windows.zip"

if (-not (Test-Path -LiteralPath $python)) {
    throw "VoiceBridge virtual environment was not found."
}

Push-Location $root
try {
    & $python -m pip install "pyinstaller==6.8.0" --index-url https://pypi.org/simple --timeout 120
    if ($LASTEXITCODE -ne 0) { throw "PyInstaller installation failed." }

    & $python -m PyInstaller --noconfirm --clean --windowed --name VoiceBridge `
        --collect-all opencc --collect-all faster_whisper --collect-all ctranslate2 `
        --hidden-import sounddevice --hidden-import pynput src\voicebridge.py
    if ($LASTEXITCODE -ne 0) { throw "VoiceBridge EXE build failed." }

    & $python -m PyInstaller --noconfirm --clean --console --name VoiceBridge-Model-Downloader `
        --collect-all modelscope --hidden-import requests src\download_model.py
    if ($LASTEXITCODE -ne 0) { throw "Model downloader EXE build failed." }

    if (Test-Path -LiteralPath $package) {
        Remove-Item -LiteralPath $package -Recurse -Force
    }
    New-Item -ItemType Directory -Force -Path $package | Out-Null
    Copy-Item -LiteralPath (Join-Path $dist "VoiceBridge") -Destination $package -Recurse -Force
    Copy-Item -LiteralPath (Join-Path $dist "VoiceBridge-Model-Downloader") -Destination $package -Recurse -Force
    Copy-Item -LiteralPath "README.md","LICENSE","THIRD_PARTY_NOTICES.md" -Destination $package -Force

    $start = @'
@echo off
cd /d "%~dp0VoiceBridge"
start "" "VoiceBridge.exe"
'@
    Set-Content -LiteralPath (Join-Path $package "Start-VoiceBridge.bat") -Value $start -Encoding ASCII

    $download = @'
@echo off
cd /d "%~dp0VoiceBridge-Model-Downloader"
"VoiceBridge-Model-Downloader.exe"
pause
'@
    Set-Content -LiteralPath (Join-Path $package "Download-Model.bat") -Value $download -Encoding ASCII

    if (Test-Path -LiteralPath $zip) {
        Remove-Item -LiteralPath $zip -Force
    }
    Compress-Archive -Path (Join-Path $package "*") -DestinationPath $zip -CompressionLevel Optimal
    Get-FileHash -Algorithm SHA256 $zip | Format-List
    Write-Host "Windows release created: $zip" -ForegroundColor Green
} finally {
    Pop-Location
}

