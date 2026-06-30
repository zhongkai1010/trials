@echo off
chcp 65001 >nul
setlocal EnableDelayedExpansion
cd /d "%~dp0.."

if exist "trials-web-api\.venv\Scripts\ruff.exe" (
  set "_RUFF=%CD%\trials-web-api\.venv\Scripts\ruff.exe"
) else (
  where ruff >nul 2>&1
  if errorlevel 1 (
    set "_RUFF_PY=1"
  ) else (
    set "_RUFF=ruff"
  )
)

set "EXIT_CODE=0"
for %%M in (trials-cfdi-captcha trials-spider trials-web-api trials-spider-runner) do (
  call :format_module "%%M"
  if errorlevel 1 set "EXIT_CODE=1"
)

echo.
echo ============================================================
if "%EXIT_CODE%"=="0" (
  echo  [ruff] 全部子模块格式化完成
) else (
  echo  [ruff] 完成，部分子模块存在错误 ^(exit %EXIT_CODE%^)
)
echo ============================================================
endlocal
exit /b %EXIT_CODE%

:format_module
set "MOD=%~1"
echo.
echo ============================================================
echo  [ruff] %MOD%
echo ============================================================
pushd "%MOD%"
echo.
echo  [1/2] ruff format ...
echo.
if defined _RUFF_PY (
  python -m ruff format .
) else (
  "%_RUFF%" format .
)
if errorlevel 1 (
  popd
  exit /b 1
)
echo.
echo  [2/2] ruff check --fix ...
echo.
if defined _RUFF_PY (
  python -m ruff check --fix .
) else (
  "%_RUFF%" check --fix .
)
set "ERR=!errorlevel!"
popd
exit /b !ERR!
