# PowerShell Environment Setup Script for Auto CmdCam
$ErrorActionPreference = "Stop"

Write-Host "[+] Initializing Auto CmdCam Virtual Environment Setup..." -ForegroundColor Cyan

$VenvDir = Join-Path $PSScriptRoot ".venv"

if (-not (Test-Path $VenvDir)) {
    Write-Host "[+] Creating virtual environment in $VenvDir..." -ForegroundColor Yellow
    python -m venv $VenvDir
} else {
    Write-Host "[+] Virtual environment already exists in $VenvDir." -ForegroundColor Green
}

$PythonExe = Join-Path $VenvDir "Scripts\python.exe"
$PipExe = Join-Path $VenvDir "Scripts\pip.exe"

Write-Host "[+] Upgrading pip..." -ForegroundColor Yellow
& $PythonExe -m pip install --upgrade pip

Write-Host "[+] Installing dependencies from requirements.txt..." -ForegroundColor Yellow
& $PipExe install -r (Join-Path $PSScriptRoot "requirements.txt")

Write-Host "[+] Setup complete! Virtual environment is ready." -ForegroundColor Green
