@echo off
echo ==========================================
echo RESTARTING EDUTRAC BACKEND
echo ==========================================
echo.
echo 1. Stopping any running python/uvicorn processes...
taskkill /F /IM python.exe /T >nul 2>&1
taskkill /F /IM uvicorn.exe /T >nul 2>&1

echo.
timeout /t 2 /nobreak >nul

echo 2. Starting backend server...
cd /d "c:\Users\win 10\OneDrive\Desktop\Edu_Trac-frontend\backend"

if exist venv (
    echo Activating virtual environment...
    call venv\Scripts\activate
)

python -m uvicorn main:app --reload --port 8000
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo ERROR: Failed to start backend. 
    echo Please make sure python is installed and you are in the correct directory.
)

pause
