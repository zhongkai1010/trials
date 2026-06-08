@echo off
setlocal
cd /d "%~dp0../../../trials-spider"
set "PYTHONPATH=%CD%;%CD%\apps\institution"
python "apps/institution/workers/11_cn_baidu_baike/run.py" %*
endlocal
