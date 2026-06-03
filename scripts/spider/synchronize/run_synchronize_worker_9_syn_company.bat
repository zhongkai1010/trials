@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%"
cd "apps\synchronize"
python -m workers.9_syn_company.main %*
endlocal
