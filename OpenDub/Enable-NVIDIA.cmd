@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\pyvenv.cfg" for /d %%P in (".runtime\python\cpython-3.12.*") do if exist "%%~P\python.exe" "%%~P\python.exe" -I -S repair_path.py
if not exist ".venv\installed-v1" (
  echo Please run Start.cmd first.
  pause
  exit /b 1
)
echo Optional NVIDIA libraries for ASR only. Large download. Close OpenDub first.
pause
.runtime\uv.exe pip install --python .venv\Scripts\python.exe "nvidia-cublas-cu12>=12.4,<13" "nvidia-cudnn-cu12>=9,<10" "nvidia-cuda-runtime-cu12>=12.4,<13"
if errorlevel 1 goto error
.venv\Scripts\python.exe engine.py --probe
if errorlevel 1 goto error
echo GPU probe passed. Reopen Start.cmd.
pause
exit /b 0
:error
echo GPU unavailable. Start.cmd will still work with CPU.
pause
exit /b 1
