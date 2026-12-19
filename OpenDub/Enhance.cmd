@echo off
setlocal
cd /d "%~dp0" || exit /b 1
if exist ".venv\pyvenv.cfg" for /d %%P in (".runtime\python\cpython-3.12.*") do if exist "%%~P\python.exe" "%%~P\python.exe" -I -S repair_path.py
chcp 65001 >nul
set "PYTHONUTF8=1"
if not exist ".venv\Scripts\python.exe" (
  echo Run Start.cmd first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" models.py --enhance
if errorlevel 1 (
  echo Installation failed. See details above.
  pause
  exit /b 1
)
echo Ready. Restart OpenDub.
pause
