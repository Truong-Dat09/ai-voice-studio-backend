$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$Python = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $Python)) {
    throw ".venv is missing. Run tools\setup_backend.ps1 first."
}
Write-Host "Installing optional Kokoro runtime..."
& $Python -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw "pip upgrade failed." }
& $Python -m pip install -e "$ProjectRoot[kokoro]"
if ($LASTEXITCODE -ne 0) { throw "Kokoro installation failed." }
Write-Host "Kokoro Python runtime installed."
Write-Host "Install espeak-ng x64 separately on Windows, then restart PowerShell."
