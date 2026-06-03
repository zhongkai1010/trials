@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%;%CD%\apps\investigator"
python -m workers.10_cn_match.main %*
endlocal
