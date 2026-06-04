@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%"
cd "apps\cde"
python "workers/3_review_new/run.py" %*
endlocal
