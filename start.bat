@echo off
setlocal
cd /d "%~dp0"
title Neon Descent

rem ---- 1) check python ----
where python >nul 2>nul
if errorlevel 1 (
  echo [ERROR] Python is not installed or not in PATH.
  echo         Install it from https://www.python.org/downloads/
  echo         Important: tick "Add python.exe to PATH" during install.
  pause
  exit /b 1
)

rem ---- 2) check flask, install if missing ----
python -c "import flask" >nul 2>nul
if errorlevel 1 (
  echo [..] Flask not found. Installing dependencies...
  python -m pip install -r requirements.txt
  if errorlevel 1 (
    echo [ERROR] Could not install Flask automatically.
    echo         Run manually:  python -m pip install -r requirements.txt
    pause
    exit /b 1
  )
)

rem ---- 3) start the game server ----
echo [OK] Starting Neon Descent server...
start "Neon Descent Server" /min python app.py

rem ---- 4) open the browser once the server is up ----
timeout /t 3 /nobreak >nul
start "" "http://127.0.0.1:8000"

echo.
echo  Game is running at  http://127.0.0.1:8000
echo  Close the minimized "Neon Descent Server" window to stop it.
echo.
pause
