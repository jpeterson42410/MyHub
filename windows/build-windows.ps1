# PowerShell build script for MyHub-Windows.exe (Windows 10/11)
$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

if (-not (Test-Path ".venv-win")) {
    python -m venv .venv-win
}

.\.venv-win\Scripts\pip install --upgrade pip
.\.venv-win\Scripts\pip install -r windows\requirements-windows.txt

.\.venv-win\Scripts\pyinstaller `
    --noconfirm `
    --clean `
    --onefile `
    --windowed `
    --name "MyHub-Windows" `
    --paths "backend" `
    --add-data "backend\web;web" `
    --add-data "backend\fortunes.py;backend" `
    --add-data "backend\moon.py;backend" `
    --add-data "backend\server.py;backend" `
    --hidden-import "tzdata" `
    --hidden-import "pystray._win32" `
    windows\myhub_tray.py

Write-Host ""
Write-Host "Build complete: dist\MyHub-Windows.exe" -ForegroundColor Green
