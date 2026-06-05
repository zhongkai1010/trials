@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%"
cd "apps\cde"
set "PYTHONPATH=%PYTHONPATH%;%CD%"
python "workers/12_material_api/run.py" %*
endlocal
