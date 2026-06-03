@echo off
setlocal

cd /d "%~dp0../../trials-web-api"

if exist ".venv\Scripts\python.exe" (
  .venv\Scripts\python.exe -m uvicorn app.main:app --reload
) else (
  python -m uvicorn app.main:app --reload
)
