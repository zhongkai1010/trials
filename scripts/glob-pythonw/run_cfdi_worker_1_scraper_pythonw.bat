@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%"
cd "apps\cfdi"
start pythonw -m workers.scraper %*
endlocal
