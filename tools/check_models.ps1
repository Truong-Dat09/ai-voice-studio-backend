$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$Python = Join-Path $ProjectRoot ".venv\Scripts\python.exe"

if (-not (Test-Path $Python)) {
    throw "Virtual environment not found. Run tools\setup_backend.ps1 first."
}

& $Python (Join-Path $ProjectRoot "scripts\check_models.py") @args
if ($LASTEXITCODE -ne 0) {
    throw "Model Manager check failed with exit code $LASTEXITCODE."
}
