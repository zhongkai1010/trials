@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%"
cd "apps\cfdi"
set "PYTHONPATH=%PYTHONPATH%;%CD%"
python "workers/8_address/run.py" %*
endlocal
