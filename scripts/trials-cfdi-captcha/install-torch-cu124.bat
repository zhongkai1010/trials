@echo off
setlocal
cd /d "%~dp0../../trials-cfdi-captcha"
REM 在已激活的 conda/venv 中运行，确保 pip 指向当前环境
pip uninstall torch torchvision torchaudio -y
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu121
REM Verify install; Python uses \u escapes so this line stays ASCII-safe in CMD.
python -c "import torch;a=torch.cuda.is_available();print(f'CUDA \u662f\u5426\u53ef\u7528: {a}');print(f'\u663e\u5361\u540d\u79f0: {torch.cuda.get_device_name(0) if a else chr(0x65E0)}')"
exit /b %ERRORLEVEL%
