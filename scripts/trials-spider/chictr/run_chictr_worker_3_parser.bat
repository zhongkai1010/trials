@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%"
cd "apps\chictr"
set "PYTHONPATH=%PYTHONPATH%;%CD%"
python "workers/3_parser/run.py" %*
endlocal
