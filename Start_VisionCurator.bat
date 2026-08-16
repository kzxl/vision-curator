@echo off
title VisionCurator AI - Canon 5D Mark II Studio
color 0A

echo =========================================================================
echo    VISIONCURATOR AI - CANON 5D MARK II STUDIO (DESKTOP APP)
echo =========================================================================
echo.

set PYTHON_CMD=
where python >nul 2>&1
if %errorlevel% equ 0 (
    set PYTHON_CMD=python
) else (
    where py >nul 2>&1
    if %errorlevel% equ 0 (
        set PYTHON_CMD=py
    )
)

if "%PYTHON_CMD%"=="" (
    echo [ERROR] Python not found on your system!
    echo Please install Python 3.10+ and check "Add Python to PATH".
    echo Download at: https://www.python.org/downloads/
    echo.
    pause
    exit /b 1
)

echo [1/2] Checking Python environment...

%PYTHON_CMD% -c "import customtkinter, cv2, imagehash, PIL" >nul 2>&1
if %errorlevel% neq 0 (
    echo [NOTICE] Installing required libraries for the first time...
    %PYTHON_CMD% -m pip install -r requirements.txt
    if %errorlevel% neq 0 (
        echo [ERROR] Failed to install dependencies. Please check Internet connection.
        pause
        exit /b 1
    )
) else (
    echo [OK] Python environment and AI libraries are ready!
)

echo.
echo [2/2] Launching VisionCurator AI Desktop App...
echo.

%PYTHON_CMD% app_desktop.py
if %errorlevel% neq 0 (
    echo.
    echo [ERROR] Application exited with code %errorlevel%.
    pause
)
