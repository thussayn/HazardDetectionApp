@echo off
title Industrial Safety System

echo ==============================
echo  Industrial Safety Project
echo ==============================

REM تفعيل الـ Virtual Environment
echo Activating virtual environment...
call venv\Scripts\activate.bat

REM تشغيل AI Detection
echo Starting AI Detection...
start cmd /k "call venv\Scripts\activate.bat && python run_demo.py"

REM انتظار بسيط
timeout /t 3 >nul

REM تشغيل Dashboard
echo Starting Dashboard...
start cmd /k "call venv\Scripts\activate.bat && uvicorn dashboard:app --host 127.0.0.1 --port 8000"

echo.
echo System is running.
echo Dashboard: http://localhost:8000
pause
