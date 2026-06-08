@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%"
python "apps\syn_mysql\main.py" %*
endlocal
