@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%"
cd "apps\syn_sqlite"
set "PYTHONPATH=%PYTHONPATH%;%CD%"
python "workers/2_syn_cfdi/run.py" %*
endlocal
