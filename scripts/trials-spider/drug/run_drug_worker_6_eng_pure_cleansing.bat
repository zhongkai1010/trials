@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%;%CD%\apps\drug"
python "apps/drug/workers/6_eng_pure_cleansing/run.py" %*
endlocal
