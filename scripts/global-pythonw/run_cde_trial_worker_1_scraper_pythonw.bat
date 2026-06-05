@echo off
setlocal
cd /d "%~dp0../../trials-spider"
set "PYTHONPATH=%CD%"
cd "apps\cde_trial"
set "PYTHONPATH=%PYTHONPATH%;%CD%"
start pythonw "workers/1_scraper/run.py" %*
endlocal
