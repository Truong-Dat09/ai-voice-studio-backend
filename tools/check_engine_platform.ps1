$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$Python = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
$Script = Join-Path $ProjectRoot "scripts\check_engine_platform.py"

if (-not (Test-Path $Python)) {
    throw "Virtual environment not found. Run tools\setup_backend.ps1 first."
}
if (-not (Test-Path $Script)) {
    throw "Engine platform script not found: $Script"
}

Push-Location $ProjectRoot
try {
    & $Python $Script @args
    if ($LASTEXITCODE -ne 0) {
        throw "Engine platform check failed with exit code $LASTEXITCODE."
    }
}
finally {
    Pop-Location
}
