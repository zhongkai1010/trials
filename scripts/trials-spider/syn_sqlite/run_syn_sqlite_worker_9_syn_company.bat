@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%"
cd "apps\syn_sqlite"
set "PYTHONPATH=%PYTHONPATH%;%CD%"
python "workers/9_syn_company/run.py" %*
endlocal
