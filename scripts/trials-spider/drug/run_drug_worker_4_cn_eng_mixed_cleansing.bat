@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%;%CD%\apps\drug"
python "apps/drug/workers/4_cn_eng_mixed_cleansing/run.py" %*
endlocal
