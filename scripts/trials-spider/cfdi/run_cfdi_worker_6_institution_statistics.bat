@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%"
cd "apps\cfdi"
set "PYTHONPATH=%PYTHONPATH%;%CD%"
python "workers/6_institution_statistics/run.py" %*
endlocal
