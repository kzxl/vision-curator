@echo off
title Canon 5D Mark II - AI Photo Studio
color 0A
echo =========================================================================
echo    CANON 5D MARK II - AI PHOTO STUDIO (DESKTOP APP PORTABLE)
echo =========================================================================
echo.
echo [1/2] Dang kiem tra va khoi tao thu vien phu thuoc...

py -c "import customtkinter, cv2, ultralytics, exifread, imagehash" >nul 2>&1
if %errorlevel% neq 0 (
    echo [THONG BAO] Dang tu dong cai dat thu vien phu thuoc (lan dau tien)...
    py -m pip install -r requirements.txt
) else (
    echo [OK] Moi truong Python va 5 Mini-AI da san sang!
)

echo.
echo [2/2] Dang mo ung dung Canon 5D Mark II AI Photo Studio...
echo.

start "" pyw app_desktop.py
