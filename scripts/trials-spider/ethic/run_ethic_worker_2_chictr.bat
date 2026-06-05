@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%;%CD%\apps\ethic"
python "apps/ethic/workers/2_chictr/run.py" %*
endlocal
