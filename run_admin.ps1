$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$VenvDir = Join-Path $PSScriptRoot ".venv"
$VenvPython = Join-Path $VenvDir "Scripts\python.exe"

if (-not (Test-Path $VenvPython)) {
    Write-Host "Creating virtual environment in .venv..." -ForegroundColor Cyan
    python -m venv $VenvDir
    Write-Host "Installing dependencies from requirements.txt..." -ForegroundColor Cyan
    & $VenvPython -m pip install --upgrade pip | Out-Null
    & $VenvPython -m pip install -r (Join-Path $PSScriptRoot "requirements.txt")
} else {
    # Ensure packages are present
    & $VenvPython -c "import fastapi, uvicorn, requests, PIL" 2>$null
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Installing missing dependencies..." -ForegroundColor Cyan
        & $VenvPython -m pip install -r (Join-Path $PSScriptRoot "requirements.txt")
    }
}

$GamesJson = Join-Path $PSScriptRoot "data\games.json"
$CsvFile = Join-Path $PSScriptRoot "bgg_import.csv"
if ((-not (Test-Path $GamesJson)) -and (Test-Path $CsvFile)) {
    Write-Host "Seeding initial database from bgg_import.csv..." -ForegroundColor Cyan
    & $VenvPython (Join-Path $PSScriptRoot "import_csv.py")
    & $VenvPython (Join-Path $PSScriptRoot "publish.py") --build-only
}

$Url = "http://127.0.0.1:8000"
Write-Host "Starting local admin server at $Url (Ctrl+C to stop)..." -ForegroundColor Green

Start-Job -ScriptBlock {
    param($targetUrl)
    for ($i = 0; $i -lt 30; $i++) {
        Start-Sleep -Milliseconds 300
        try {
            $null = Invoke-WebRequest -Uri $targetUrl -UseBasicParsing -TimeoutSec 1
            Start-Process $targetUrl
            break
        } catch {
            # Wait for uvicorn to bind
        }
    }
} -ArgumentList $Url | Out-Null

& $VenvPython -m uvicorn app:app --host 127.0.0.1 --port 8000
