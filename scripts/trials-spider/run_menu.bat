@echo off
chcp 65001 > nul
setlocal
cd /d "%~dp0"

python "%~dp0run_menu.py" %*
if %errorlevel% equ 9009 (
    py -3 "%~dp0run_menu.py" %*
)

endlocal
