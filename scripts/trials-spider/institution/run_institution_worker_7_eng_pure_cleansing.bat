@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%;%CD%\apps\institution"
python "apps/institution/workers/7_eng_pure_cleansing/run.py" %*
endlocal
