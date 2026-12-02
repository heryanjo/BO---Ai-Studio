@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  py -3 -m venv .venv
  if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -r requirements.txt
if errorlevel 1 goto failed
".venv\Scripts\python.exe" manage.py migrate --noinput
if errorlevel 1 goto failed
".venv\Scripts\python.exe" scripts\build_samples.py
if errorlevel 1 goto failed
".venv\Scripts\python.exe" manage.py local_studio
if errorlevel 1 goto failed
exit /b 0
:failed
echo Studio could not start. Check the messages above.
pause
exit /b 1
