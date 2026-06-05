@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%;%CD%\apps\drug"
python "apps\drug\main.py" %*
endlocal
