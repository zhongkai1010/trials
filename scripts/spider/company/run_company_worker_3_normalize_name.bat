@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%;%CD%\apps\company"
python -m workers.3_normalize_name.main %*
endlocal
