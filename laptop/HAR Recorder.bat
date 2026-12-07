@echo off
rem HAR Recorder: double-click to start the dashboard (Windows).
rem Keep this window open while you use the dashboard; closing it stops the dashboard.

pushd "%~dp0"
title HAR Recorder
echo Starting HAR Recorder...

rem 1. Find a working Python 3.9 or newer: first the "py" launcher, then "python".
rem    (On Windows, "python" may only be a shortcut to the Microsoft Store, so we test it.)
set "PY="
py -3 -c "import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)" >nul 2>nul && set "PY=py -3"
if not defined PY python -c "import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)" >nul 2>nul && set "PY=python"
if not defined PY (
  echo.
  echo Python 3.9 or newer is needed. Install it from https://www.python.org/downloads/
  echo and double-click this file again.
  pause
  exit /b 1
)

rem 2. A private Python environment inside this folder, so nothing else on the PC is changed.
rem    If it is broken (half-made, folder moved, Python updated), throw it away and make it again.
".venv\Scripts\python.exe" -m pip --version >nul 2>nul
if errorlevel 1 (
  if exist ".venv" rmdir /s /q ".venv"
  echo First start: setting things up. This takes a minute or two...
  %PY% -m venv .venv
  if errorlevel 1 goto venv_failed
  ".venv\Scripts\python.exe" -m pip install --quiet --disable-pip-version-check --upgrade pip
  if errorlevel 1 goto no_internet
)

rem 3. Install the packages, but only when requirements.txt is new or changed.
rem    (So the dashboard also starts without internet once it has been set up.)
fc /b requirements.txt ".venv\requirements.installed" >nul 2>nul
if errorlevel 1 (
  echo Installing the required packages...
  ".venv\Scripts\python.exe" -m pip install --quiet --disable-pip-version-check -r requirements.txt
  if errorlevel 1 goto no_internet
  copy /y requirements.txt ".venv\requirements.installed" >nul
)

rem 4. Start the dashboard (it opens the browser by itself).
".venv\Scripts\python.exe" dashboard.py
echo.
echo The dashboard has stopped.
pause
exit /b 0

:venv_failed
echo.
echo Could not create the Python environment.
pause
exit /b 1

:no_internet
echo.
echo Could not install the required packages. Check your internet connection and try again.
pause
exit /b 1
