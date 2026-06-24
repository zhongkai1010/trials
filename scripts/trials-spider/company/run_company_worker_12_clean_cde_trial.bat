@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%;%CD%\apps\company"
python "apps/company/workers/12_clean_cde_trial/run.py" %*
endlocal