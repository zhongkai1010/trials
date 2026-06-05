@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%"
cd "apps\synchronize"
set "PYTHONPATH=%PYTHONPATH%;%CD%"
python "workers/9_syn_company/run.py" %*
endlocal
