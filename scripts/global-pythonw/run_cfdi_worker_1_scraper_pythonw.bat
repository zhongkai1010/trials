@echo off
setlocal
cd /d "%~dp0../../trials-spider"
set "PYTHONPATH=%CD%"
cd "apps\cfdi"
set "PYTHONPATH=%PYTHONPATH%;%CD%"
start pythonw "workers/1_scraper/run.py" %*
endlocal
