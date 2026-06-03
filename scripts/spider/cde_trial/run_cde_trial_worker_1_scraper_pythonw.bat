@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%"
cd "apps\cde_trial"
start pythonw -m workers.scraper %*
endlocal
