@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%;%CD%\apps\institution"
python -m workers.13_cn_api.main %*
endlocal

