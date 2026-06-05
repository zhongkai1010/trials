@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%;%CD%\apps\ethic"
python "apps/ethic/workers/4_cn_eng_mixed_cleansing/run.py" %*
endlocal
