@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%;%CD%\apps\ethic"
python "workers/3_normalize_name/run.py" %*
endlocal
