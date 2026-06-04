@echo off
cd /d "%~dp0..\..\trials-web-admin"
echo ========================================
echo  Prettier formatting trials-web-admin...
echo ========================================
call npx prettier --write "src/**/*.{vue,ts,js,css,scss,json,md}" --config prettier.config.js
if %errorlevel% neq 0 (
  echo [ERROR] Prettier formatting failed
  pause
  exit /b 1
)
echo Formatting completed.
pause
