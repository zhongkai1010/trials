@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%;%CD%\apps\company"
python "apps/company/workers/11_clean_cde/run.py" %*
endlocal