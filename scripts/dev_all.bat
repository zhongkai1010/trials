@echo off
chcp 65001 >nul
python "%~dp0utils\dev_all.py"
exit /b %ERRORLEVEL%
