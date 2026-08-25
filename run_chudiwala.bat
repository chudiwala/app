@echo off
title Chudi Wala Store Launcher
color 0A

echo.
echo  ==========================================
echo     CHUDI WALA STORE — STARTING UP
echo  ==========================================
echo.

:: Move to the folder where this .bat file is located
cd /d "%~dp0"

:: ---- Step 1: Check Python ----
echo  [1/4] Checking Python installation...
python --version >nul 2>&1
if errorlevel 1 (
    echo.
    echo  [ERROR] Python is not installed on this computer!
    echo  Please download and install Python from:
    echo  https://www.python.org/downloads/
    echo.
    echo  IMPORTANT: During install, tick the checkbox:
    echo  "Add Python to PATH"
    echo.
    pause
    exit /b 1
)
echo  [OK] Python found!
echo.

:: ---- Step 2: Install/update dependencies ----
echo  [2/4] Installing dependencies (first time may take 1-2 minutes)...
python -m pip install -r requirements.txt --quiet --disable-pip-version-check
if errorlevel 1 (
    echo  [WARNING] Some packages may not have installed correctly.
    echo  Trying to continue anyway...
)
echo  [OK] Dependencies ready!
echo.

:: ---- Step 3: Kill any existing instance on port 3000 ----
echo  [3/4] Cleaning up any old running instances...
for /f "tokens=5" %%a in ('netstat -aon 2^>nul ^| findstr ":3000 "') do (
    taskkill /PID %%a /F >nul 2>&1
)
timeout /t 1 /nobreak >nul
echo  [OK] Port 3000 is free!
echo.

:: ---- Step 4: Start the server in a minimized background window ----
echo  [4/4] Starting Chudi Wala server...
start "ChudiWala-Server" /min python app.py

:: Wait for server to start up (Flask needs ~2-3 seconds)
echo.
echo  Please wait, server is starting...
timeout /t 4 /nobreak >nul

:: ---- Open browser tabs ----
echo  Opening browser...
start http://localhost:3000
timeout /t 1 /nobreak >nul
start http://localhost:3000/admin/login

echo.
echo  ==========================================
echo   Store is RUNNING!
echo.
echo   Customer Website : http://localhost:3000
echo   Admin Panel      : http://localhost:3000/admin
echo   Admin Password   : Check config.json
echo.
echo   To STOP the store: Run stop_chudiwala.bat
echo  ==========================================
echo.
echo  You can close this window now.
echo  The store will keep running in the background.
echo.
pause
