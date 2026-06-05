@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%"
cd "apps\cde"
set "PYTHONPATH=%PYTHONPATH%;%CD%"
python "workers/5_review_direct/run.py" %*
endlocal
