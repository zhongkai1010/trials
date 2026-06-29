@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%"
cd "apps\cde"
set "PYTHONPATH=%PYTHONPATH%;%CD%"
python "workers/11_market_drug/run.py" %*
endlocal
