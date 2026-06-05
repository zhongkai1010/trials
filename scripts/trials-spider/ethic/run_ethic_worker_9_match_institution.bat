@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%;%CD%\apps\ethic"
python "apps/ethic/workers/9_match_institution/run.py" %*
endlocal
