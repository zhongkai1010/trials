@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%"
start "" pythonw "apps\investigator\main.py" %*
endlocal
