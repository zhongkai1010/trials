@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%;%CD%\apps\investigator"
python "apps/investigator/workers/13_clean_ctr/run.py" %*
endlocal