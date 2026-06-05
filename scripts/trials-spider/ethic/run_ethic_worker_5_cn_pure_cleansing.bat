@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%;%CD%\apps\ethic"
python "apps/ethic/workers/5_cn_pure_cleansing/run.py" %*
endlocal
