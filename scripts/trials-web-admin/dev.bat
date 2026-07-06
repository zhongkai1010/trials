@echo off
setlocal
set "EXIT_CODE=0"

REM Run pnpm dev from repo root (this script lives in scripts/)
pushd "%~dp0../../trials-web-admin"

echo [dev] cwd: %cd%
echo.
echo [dev] running: pnpm run dev
echo.

pnpm run dev
set "EXIT_CODE=%errorlevel%"

echo.
echo [dev] exit_code=%EXIT_CODE%
echo Press any key to close...
pause >nul

popd
endlocal
exit /b %EXIT_CODE%
