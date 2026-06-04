@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%;%CD%\apps\drug"
python "workers/7_none_lang_cleansing/run.py" %*
endlocal
