@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%;%CD%\apps\company"
python "apps/company/workers/9_cn_match_nmpa/run.py" %*
endlocal
