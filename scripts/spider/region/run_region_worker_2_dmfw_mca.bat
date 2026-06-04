@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%"
cd "apps\region"
python "workers/2_dmfw_mca/run.py" %*
endlocal
