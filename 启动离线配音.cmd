@echo off
setlocal
cd /d "%~dp0OpenDub" || exit /b 1
if exist ".venv\pyvenv.cfg" for /d %%P in (".runtime\python\cpython-3.12.*") do if exist "%%~P\python.exe" "%%~P\python.exe" -I -S repair_path.py
chcp 65001 >nul
set "PYTHONUTF8=1"
set "HF_HUB_OFFLINE=1"
set "OPENDUB_MODELS=models"
title OpenDub
if not exist ".venv\Scripts\python.exe" (
    echo 未找到运行环境。请先联网运行 OpenDub 文件夹中的 Start.cmd。
    goto failed
)
echo 正在检查本机模型，请保留此窗口。
".venv\Scripts\python.exe" models.py --offline || goto failed
if /i "%~1"=="--check" exit /b 0
".venv\Scripts\python.exe" app.py
if errorlevel 1 goto failed
exit /b 0
:failed
pause
exit /b 1
