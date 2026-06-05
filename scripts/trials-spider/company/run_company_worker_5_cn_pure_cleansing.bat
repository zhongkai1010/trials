@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%;%CD%\apps\company"
python "apps/company/workers/5_cn_pure_cleansing/run.py" %*
endlocal
