@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%"
start "" pythonw "apps\institution\main.py" %*
endlocal
