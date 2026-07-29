$ErrorActionPreference = "Stop"
$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$Python = Join-Path $ProjectRoot ".venv\Scripts\python.exe"

if (-not (Test-Path $Python)) {
    throw ".venv Python was not found. Run tools\setup_backend.ps1 first."
}

& $Python (Join-Path $ProjectRoot "scripts\check_engine_plugins.py") @args
if ($LASTEXITCODE -ne 0) {
    throw "Engine plugin check failed with exit code $LASTEXITCODE."
}
