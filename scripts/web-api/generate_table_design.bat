@echo off
cd /d "%~dp0../../trials-web-api"
python "%~dp0generate_table_design_xlsx.py"
if not errorlevel 1 goto ok
echo FAILED.
pause
exit /b 1
:ok
echo OK.
exit /b 0
