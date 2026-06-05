@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%;%CD%\apps\drug"
python "apps/drug/workers/10_cn_match/run.py" %*
endlocal
