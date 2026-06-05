@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%"
cd "apps\synchronize"
set "PYTHONPATH=%PYTHONPATH%;%CD%"
python "workers/1_syn_region/run.py" %*
endlocal
