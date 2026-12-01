# E.L.I.Z.A. Windows Installer Build Script
# Prerequisites: Python 3.11+, Node 20+, Rust/Cargo, PyInstaller (`pip install pyinstaller`), Tauri CLI (`npm i -D @tauri-apps/cli`)
$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$BinDir = Join-Path $Root "studio-ui\src-tauri\binaries"
New-Item -ItemType Directory -Force -Path $BinDir | Out-Null

Write-Host "[1/3] Building studio-ui frontend..."
Push-Location (Join-Path $Root "studio-ui")
npm run build
Pop-Location

Write-Host "[2/3] Packaging Python backend sidecar (PyInstaller)..."
Push-Location $Root
python -m PyInstaller `
  --onefile `
  --name "eliza-backend-x86_64-pc-windows-msvc" `
  --distpath $BinDir `
  --hidden-import "ecos.api.main" `
  --hidden-import "aiosqlite" `
  --hidden-import "litellm" `
  run_eliza_studio.py
Pop-Location

Write-Host "[3/3] Building Tauri Windows installer (.msi / .exe)..."
Push-Location (Join-Path $Root "studio-ui")
npx tauri build
Pop-Location

Write-Host "Done! Installers are in studio-ui\src-tauri\target\release\bundle\"
