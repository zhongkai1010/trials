@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%;%CD%\apps\institution"
python "apps/institution/workers/17_project_pending_statistics/run.py" %*
endlocal
