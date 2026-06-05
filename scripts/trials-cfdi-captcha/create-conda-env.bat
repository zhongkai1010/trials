@echo off
REM ASCII-only messages: avoids GBK/UTF-8 parsing issues in default Windows CMD.
REM Python version for conda env (must match pyproject.toml requires-python, e.g. 3.10.x series).
setlocal
set PYVER=3.10
cd /d "%~dp0../../trials-cfdi-captcha"

where conda >nul 2>nul
if errorlevel 1 (
  echo ERROR: conda not found. Install Miniconda/Anaconda, use Anaconda Prompt, or add conda to PATH.
  exit /b 1
)

echo Creating conda env: captcha_env  Python %PYVER%  per pyproject.toml
echo.
call conda create -n captcha_env python=%PYVER% -y
if errorlevel 1 (
  echo.
  echo NOTE: conda create failed or env already exists. Continuing with activate + pip.
)

echo.
echo Activating captcha_env, then: python -m pip install -r requirements.txt
call conda activate captcha_env
if errorlevel 1 (
  echo ERROR: conda activate captcha_env failed.
  exit /b 1
)

python -m pip install -r requirements.txt
if errorlevel 1 (
  echo ERROR: pip install failed.
  exit /b %ERRORLEVEL%
)

echo.
echo Running: python src\main.py
python src\main.py
exit /b %ERRORLEVEL%
