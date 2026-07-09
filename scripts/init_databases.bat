@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0.."

python scripts\utils\init_databases.py %*
set "ERR=%ERRORLEVEL%"

endlocal
exit /b %ERR%
