$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')
uv sync --locked --python 3.12
if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed' }
New-Item -ItemType Directory -Force data | Out-Null
uv run alembic upgrade head
if ($LASTEXITCODE -ne 0) { throw 'Migration failed' }
if (-not (Test-Path data/local-access.txt)) {
    uv run python -m procureiq.bootstrap --name 'Local workspace' --output data/local-access.txt
}
Write-Host 'Access key is in data/local-access.txt. Keep it private. Open http://127.0.0.1:5173/ProcureIQ/#/app'
Start-Process -FilePath 'uv' -ArgumentList @('run','uvicorn','procureiq.main:app','--host','127.0.0.1','--port','8001') -WindowStyle Hidden
npm.cmd ci --prefix apps/web
npm.cmd run dev --prefix apps/web -- --host 127.0.0.1 --port 5173
