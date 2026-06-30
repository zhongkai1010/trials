@echo off
chcp 65001 >nul
setlocal

cd /d "%~dp0..\..\trials-spider-runner"
set "PYTHONPATH=%CD%"

if exist "..\trials-spider\.venv\Scripts\python.exe" (
  "..\trials-spider\.venv\Scripts\python.exe" main.py %*
) else if exist "..\trials-web-api\.venv\Scripts\python.exe" (
  "..\trials-web-api\.venv\Scripts\python.exe" main.py %*
) else (
  python main.py %*
)

endlocal
