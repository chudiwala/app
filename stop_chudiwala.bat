@echo off
title Chudi Wala Store — Stopping
color 0C

echo.
echo  ==========================================
echo     CHUDI WALA STORE — STOPPING
echo  ==========================================
echo.
echo  Stopping server on port 3000...
echo.

:: Kill process using port 3000
set FOUND=0
for /f "tokens=5" %%a in ('netstat -aon 2^>nul ^| findstr ":3000 "') do (
    if not "%%a"=="0" (
        echo  Stopping process %%a...
        taskkill /PID %%a /F >nul 2>&1
        set FOUND=1
    )
)

:: Also try to kill by window title
taskkill /FI "WINDOWTITLE eq ChudiWala-Server" /F >nul 2>&1

if "%FOUND%"=="1" (
    echo  [DONE] Chudi Wala Store has been stopped.
) else (
    echo  [INFO] No running store process found on port 3000.
    echo  The store may already be stopped.
)

echo.
echo  You can now close this window.
echo.
pause
