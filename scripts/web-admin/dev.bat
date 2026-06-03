@echo off
setlocal enabledelayedexpansion
set "EXIT_CODE=0"

REM Run pnpm dev from repo root (this script lives in scripts/)
pushd "%~dp0../../trials-web-admin"

echo [dev] cwd: %cd%
echo.

echo [dev] checking node version via nvm
where nvm >nul 2>nul
if errorlevel 1 (
  echo [dev] ERROR: nvm not found in PATH
  set "EXIT_CODE=1"
  goto :end
)

echo.
echo [dev] node before:
where node
for /f "delims=" %%v in ('node -v 2^>nul') do echo [dev] node -v = %%v

echo.
echo [dev] nvm list
nvm list
echo.

echo [dev] switching node to 20.18.0
nvm use 20.18.0
if errorlevel 1 (
  echo [dev] ERROR: failed to run "nvm use 20.18.0"
  set "EXIT_CODE=1"
  goto :end
)

REM Ensure nvm-managed node is first in PATH for this process
if defined NVM_SYMLINK (
  set "PATH=%NVM_SYMLINK%;%PATH%"
)

echo.
echo [dev] node after:
where node
for /f "delims=" %%v in ('node -v 2^>nul') do set "NODE_VER=%%v"
if not "%NODE_VER%"=="v20.18.0" (
  echo [dev] ERROR: expected node v20.18.0 but got "%NODE_VER%"
  set "EXIT_CODE=1"
  goto :end
)

echo [dev] node=%NODE_VER%
echo.
echo [dev] running: pnpm run dev
echo.

pnpm run dev
set "EXIT_CODE=%errorlevel%"

:end
echo.
echo [dev] exit_code=%EXIT_CODE%
echo Press any key to close...
pause >nul

popd
endlocal
exit /b %EXIT_CODE%
