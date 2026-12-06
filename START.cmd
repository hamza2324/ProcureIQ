@echo off
cd /d "%~dp0"
where uv >nul 2>nul
if errorlevel 1 (
  echo Install uv first: pip install uv
  pause
  exit /b 1
)
uv sync --locked --python 3.12
if errorlevel 1 exit /b 1
uv run python -m procureiq
