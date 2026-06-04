@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%;%CD%\apps\drug"
python "workers/10_cn_match/run.py" %*
endlocal
