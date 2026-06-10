@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%;%CD%\apps\investigator"
python "apps/investigator/workers/6_cn_eng_mixed_cleansing/run.py" %*
endlocal
