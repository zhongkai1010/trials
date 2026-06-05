@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%"
cd "apps\region"
set "PYTHONPATH=%PYTHONPATH%;%CD%"
python "workers/3_xzqh_mca/run.py" %*
endlocal
