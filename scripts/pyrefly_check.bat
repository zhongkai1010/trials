@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0.."

python scripts\utils\pyrefly_check.py %*
set "ERR=%ERRORLEVEL%"

echo.
echo ============================================================
if %ERR%==0 (
  echo  [pyrefly] 全项目类型检查通过
) else if %ERR%==1 (
  echo  [pyrefly] 检查完成，存在类型错误 ^(exit 1^)
) else (
  echo  [pyrefly] 检查失败 ^(exit %ERR%^)
)
echo  配置: 各子项目 pyproject.toml ^(trials-spider / trials-web-api / trials-cfdi-captcha / trials-spider-runner^)
echo ============================================================

endlocal
exit /b %ERR%
