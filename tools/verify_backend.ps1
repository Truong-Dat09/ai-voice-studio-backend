$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$Python = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
Set-Location $ProjectRoot

if (-not (Test-Path $Python)) {
    throw "Virtual environment not found. Run tools\setup_backend.ps1 first."
}

function Invoke-Check {
    param(
        [Parameter(Mandatory = $true)][string]$Name,
        [Parameter(Mandatory = $true)][scriptblock]$Command
    )

    Write-Host "`n=== $Name ==="
    & $Command
    if ($LASTEXITCODE -ne 0) {
        throw "$Name failed with exit code $LASTEXITCODE."
    }
}

Invoke-Check "Compile" { & $Python -m compileall -q app scripts tests }
Invoke-Check "Ruff" { & $Python -m ruff check app scripts tests }
Invoke-Check "MyPy" { & $Python -m mypy app scripts }
Invoke-Check "Pytest" { & $Python -m pytest }

Write-Host "`nAll backend checks passed."
