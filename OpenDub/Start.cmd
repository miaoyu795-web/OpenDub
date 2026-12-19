@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\pyvenv.cfg" for /d %%P in (".runtime\python\cpython-3.12.*") do if exist "%%~P\python.exe" "%%~P\python.exe" -I -S repair_path.py
chcp 65001 >nul
set PYTHONUTF8=1
set PYTHONNOUSERSITE=1
set UV_PYTHON_INSTALL_DIR=%CD%\.runtime\python
if exist ".venv\Scripts\python.exe" if exist ".venv\installed-v1" goto models
if not exist ".runtime\uv.exe" (
  echo Installing the Python environment manager...
  powershell.exe -NoProfile -Command "$ErrorActionPreference='Stop'; [Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12; New-Item -Force -ItemType Directory .runtime | Out-Null; $zip='.runtime\uv.zip'; Invoke-WebRequest -UseBasicParsing 'https://files.pythonhosted.org/packages/db/19/22d2671928f6d2fef1edfdbf758abbb5a0f218b69fd23bd5fd52bbe5b078/uv-0.9.27-py3-none-win_amd64.whl' -OutFile $zip; if ((Get-FileHash $zip -Algorithm SHA256).Hash -ne 'f961c53f83ae6a01e3ffacc584c91044958bc6db003e803c490e106a79981222'){throw 'Checksum failed'}; Expand-Archive -Force $zip '.runtime\tool'; Copy-Item (Get-ChildItem '.runtime\tool' -Filter 'uv.exe' -Recurse | Select-Object -First 1).FullName '.runtime\uv.exe'"
  if errorlevel 1 goto fail
)
if not exist ".venv\Scripts\python.exe" .runtime\uv.exe venv --python 3.12 .venv
if errorlevel 1 goto fail
.runtime\uv.exe pip install --python .venv\Scripts\python.exe -r requirements.txt
if errorlevel 1 goto fail
echo installed>.venv\installed-v1
:models
.venv\Scripts\python.exe models.py
if errorlevel 1 goto fail
.venv\Scripts\python.exe app.py
if errorlevel 1 goto fail
exit /b 0
:fail
echo Setup or launch failed. Check the message above and see README.md.
pause
exit /b 1
