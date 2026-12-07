@echo off
REM LoRaMapper one-click launcher (Windows).
REM  1. creates a virtual environment in .venv-win if needed (Python 3.12+)
REM  2. verifies every pinned package in requirements.txt; installs anything missing
REM  3. starts the server and opens the browser
REM Port: 47615 by default; override with  set LORAMAPPER_PORT=xxxxx  before running.
setlocal
cd /d "%~dp0"

set "VENV=.venv-win"
set "PY=%VENV%\Scripts\python.exe"
set "CHECK=import sys; sys.exit(0 if sys.version_info >= (3, 12) else 1)"

if exist "%PY%" (
  "%PY%" -c "%CHECK%" >nul 2>&1 && goto deps
  rmdir /s /q "%VENV%"
)

echo [LoRaMapper] Creating virtual environment in %VENV% ...
where uv >nul 2>&1
if %errorlevel%==0 (
  uv venv --python 3.12 "%VENV%" || goto fail
  goto deps
)

set "BASE="
py -3.14 -c "%CHECK%" >nul 2>&1 && set "BASE=py -3.14" && goto mkvenv
py -3.13 -c "%CHECK%" >nul 2>&1 && set "BASE=py -3.13" && goto mkvenv
py -3.12 -c "%CHECK%" >nul 2>&1 && set "BASE=py -3.12" && goto mkvenv
python -c "%CHECK%" >nul 2>&1 && set "BASE=python" && goto mkvenv
echo [LoRaMapper] Python 3.12 or newer is required. Install it from https://www.python.org/downloads/
echo           (tick "Add python.exe to PATH") or install uv, then run this again.
goto fail

:mkvenv
%BASE% -m venv "%VENV%" || goto fail

:deps
"%PY%" -m loramapper.checkdeps && goto run
echo [LoRaMapper] Installing dependencies from requirements.txt ...
where uv >nul 2>&1
if %errorlevel%==0 (
  uv pip install --python "%PY%" -r requirements.txt || goto fail
) else (
  "%PY%" -m pip --version >nul 2>&1 || "%PY%" -m ensurepip --upgrade
  "%PY%" -m pip install --disable-pip-version-check -r requirements.txt || goto fail
)
"%PY%" -m loramapper.checkdeps || goto fail

:run
"%PY%" -m loramapper --open %*
if errorlevel 1 goto fail
exit /b 0

:fail
echo.
echo [LoRaMapper] Startup failed - see messages above.
pause
exit /b 1
