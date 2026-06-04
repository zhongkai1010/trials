@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%"
cd "apps\cde"
python "workers/2_accept_review/run.py" %*
endlocal
