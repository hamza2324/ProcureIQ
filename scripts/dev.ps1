$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')
uv sync --locked --python 3.12
if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed' }
uv run python -m procureiq
