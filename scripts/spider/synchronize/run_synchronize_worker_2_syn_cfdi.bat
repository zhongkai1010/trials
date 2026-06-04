@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%"
cd "apps\synchronize"
python "workers/2_syn_cfdi/run.py" %*
endlocal
