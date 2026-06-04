@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%;%CD%\apps\company"
python "workers/5_cn_pure_cleansing/run.py" %*
endlocal
