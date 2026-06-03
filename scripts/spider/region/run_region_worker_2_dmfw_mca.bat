@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%"
cd "apps\region"
python -m workers.2_dmfw_mca.main %*
endlocal
