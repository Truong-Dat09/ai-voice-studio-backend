$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$Python = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $Python)) {
    throw ".venv is missing. Run tools\setup_backend.ps1 first."
}
& $Python (Join-Path $ProjectRoot "scripts\check_kokoro.py") @args
exit $LASTEXITCODE
