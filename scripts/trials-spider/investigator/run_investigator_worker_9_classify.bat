@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%;%CD%\apps\investigator"
python "apps/investigator/workers/9_classify/run.py" %*
endlocal
