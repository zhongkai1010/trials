@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%"
python "apps\cde_trial\main.py" %*
endlocal
