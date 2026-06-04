@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%;%CD%\apps\investigator"
python "workers/8_none_lang_cleansing/run.py" %*
endlocal
