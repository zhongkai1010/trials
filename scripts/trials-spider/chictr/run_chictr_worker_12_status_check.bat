@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%"
cd "apps\chictr"
set "PYTHONPATH=%PYTHONPATH%;%CD%"
python "workers/12_status_check/run.py" %*
endlocal
