@echo off
setlocal
cd /d "%~dp0"
set "PYTHONPATH="
set "PYTHONNOUSERSITE=1"
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" (
  py -3.12 -m venv .venv || python -m venv .venv || goto failed
)
if not exist .venv\raildeck-ready (
  "%PY%" -m pip install --disable-pip-version-check --only-binary=:all: -r requirements.txt || goto failed
  echo ok> .venv\raildeck-ready
)
"%PY%" src\app.py %*
if errorlevel 1 goto failed
exit /b 0
:failed
echo RailDeck could not start. Check Python 3.12 and the message above.
pause
exit /b 1
