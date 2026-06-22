@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%"
cd "apps\syn_sqlite"
set "PYTHONPATH=%PYTHONPATH%;%CD%"
python "workers/7_syn_investigator/run.py" %*
endlocal
