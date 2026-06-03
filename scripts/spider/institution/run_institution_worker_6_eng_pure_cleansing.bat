@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%;%CD%\apps\institution"
python -m workers.6_eng_pure_cleansing.main %*
endlocal
