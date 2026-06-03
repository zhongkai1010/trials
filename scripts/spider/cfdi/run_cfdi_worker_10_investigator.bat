@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%"
cd "apps\cfdi"
python -m workers.investigator %*
endlocal
