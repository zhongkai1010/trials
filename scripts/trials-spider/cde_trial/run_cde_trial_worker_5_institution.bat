@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%"
cd "apps\cde_trial"
set "PYTHONPATH=%PYTHONPATH%;%CD%"
python "workers/5_institution/run.py" %*
endlocal
