$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$Python = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
Set-Location $ProjectRoot

Write-Host "=== AI Voice Studio Backend Doctor ==="
Write-Host "Project: $ProjectRoot"

if (-not (Test-Path $Python)) {
    throw "Virtual environment not found. Run tools\setup_backend.ps1 first."
}

& $Python --version
if ($LASTEXITCODE -ne 0) { throw "Python failed to start." }

& $Python -c "import sys; print('Python executable:', sys.executable)"
if ($LASTEXITCODE -ne 0) { throw "Unable to inspect Python." }

& $Python -c "import aiosqlite, fastapi, pydantic, pydantic_settings, sqlalchemy; print('Dependencies: OK')"
if ($LASTEXITCODE -ne 0) { throw "One or more core dependencies are missing." }

& $Python -c "from app.core.config import get_settings; s=get_settings(); print('App:', s.app_name); print('Version:', s.app_version); print('Environment:', s.app_environment)"
if ($LASTEXITCODE -ne 0) { throw "Application settings could not be loaded." }

& $Python (Join-Path $ProjectRoot "scripts\check_engine_platform.py")
if ($LASTEXITCODE -ne 0) { throw "Engine platform check failed." }

Write-Host "Doctor completed successfully."
