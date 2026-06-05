@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%"
cd "apps\region"
set "PYTHONPATH=%PYTHONPATH%;%CD%"
python "workers/1_country_code/run.py" %*
endlocal
