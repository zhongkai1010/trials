@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%"
cd "apps\cde"
python "workers/17_timeline_accept/run.py" %*
endlocal
