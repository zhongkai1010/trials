@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%;%CD%\apps\drug"
python -m workers.1_cde.main %*
endlocal
