@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%;%CD%\apps\ethic"
python "apps/ethic/workers/11_clean_cde_trial/run.py" %*
endlocal