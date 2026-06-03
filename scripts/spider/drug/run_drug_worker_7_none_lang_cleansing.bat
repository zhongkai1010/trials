@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%;%CD%\apps\drug"
python -m workers.7_none_lang_cleansing.main %*
endlocal
