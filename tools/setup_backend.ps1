$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Set-Location $ProjectRoot
$VenvPython = Join-Path $ProjectRoot ".venv\Scripts\python.exe"

function Get-Python310Command {
    $pyLauncher = Get-Command py -ErrorAction SilentlyContinue
    if ($null -ne $pyLauncher) {
        & py -3.10 -c "import sys; assert sys.version_info[:2] == (3, 10); print(sys.executable)" *> $null
        if ($LASTEXITCODE -eq 0) {
            return @("py", "-3.10")
        }
    }

    $pythonCommand = Get-Command python -ErrorAction SilentlyContinue
    if ($null -ne $pythonCommand) {
        & python -c "import sys; raise SystemExit(0 if sys.version_info[:2] == (3, 10) else 1)"
        if ($LASTEXITCODE -eq 0) {
            return @("python")
        }
    }

    throw "Python 3.10 (64-bit) was not found. Install Python 3.10 and enable the py launcher."
}

function Test-VenvPython310 {
    param([Parameter(Mandatory = $true)][string]$PythonPath)

    if (-not (Test-Path $PythonPath)) {
        return $false
    }

    & $PythonPath -c "import struct,sys; raise SystemExit(0 if sys.version_info[:2] == (3,10) and struct.calcsize('P')*8 == 64 else 1)"
    return ($LASTEXITCODE -eq 0)
}

if (-not (Test-VenvPython310 -PythonPath $VenvPython)) {
    if (Test-Path (Join-Path $ProjectRoot ".venv")) {
        Write-Host "Removing incompatible virtual environment..."
        Remove-Item (Join-Path $ProjectRoot ".venv") -Recurse -Force
    }

    $pythonCommand = Get-Python310Command
    Write-Host "Creating Python 3.10 virtual environment..."
    if ($pythonCommand.Count -eq 2) {
        & $pythonCommand[0] $pythonCommand[1] -m venv .venv
    }
    else {
        & $pythonCommand[0] -m venv .venv
    }

    if ($LASTEXITCODE -ne 0 -or -not (Test-Path $VenvPython)) {
        throw "Failed to create the Python virtual environment."
    }
}

Write-Host "Upgrading packaging tools..."
& $VenvPython -m pip install --upgrade pip setuptools wheel
if ($LASTEXITCODE -ne 0) { throw "Failed to upgrade pip, setuptools, or wheel." }

Write-Host "Installing backend and development dependencies..."
& $VenvPython -m pip install -e ".[dev]"
if ($LASTEXITCODE -ne 0) { throw "Failed to install backend dependencies." }

Write-Host "Validating required imports..."
& $VenvPython -c "import aiosqlite, fastapi, pydantic, pydantic_settings, sqlalchemy; print('Core dependencies: OK')"
if ($LASTEXITCODE -ne 0) { throw "Required Python dependencies are unavailable." }

Write-Host "Backend environment: READY"
