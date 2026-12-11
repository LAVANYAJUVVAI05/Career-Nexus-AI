
@echo off
title Career Nexus AI - Launcher

echo =====================================
echo       CAREER NEXUS AI
echo =====================================

echo Starting Backend...
start "Career Nexus AI Backend" cmd /k "cd /d C:\Users\Asus\Downloads\C-N-AI\backend && call .venv\Scripts\activate.bat && uvicorn app.main:app --reload"

timeout /t 3 /nobreak >nul

echo Starting Frontend...
start "Career Nexus AI Frontend" cmd /k "cd /d C:\Users\Asus\Downloads\C-N-AI\frontend && npm run dev"

echo.
echo Career Nexus AI is starting!
echo Frontend: http://localhost:5173
echo Backend:  http://127.0.0.1:8000/docs
echo.
pause
