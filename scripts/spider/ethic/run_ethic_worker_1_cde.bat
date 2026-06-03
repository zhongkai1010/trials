@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%;%CD%\apps\ethic"
python -m workers.1_cde.main %*
endlocal
