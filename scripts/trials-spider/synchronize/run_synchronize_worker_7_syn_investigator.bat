@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%"
cd "apps\synchronize"
set "PYTHONPATH=%PYTHONPATH%;%CD%"
python "workers/7_syn_investigator/run.py" %*
endlocal
