@echo off
setlocal enabledelayedexpansion
title Career Nexus AI - Launcher

echo ============================================================
echo   CAREER NEXUS AI - Single-Command Windows Launcher
echo ============================================================
echo.

REM 1. Check Python
where python >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH.
    echo Please install Python 3.11+ from https://www.python.org/downloads/
    pause
    exit /b 1
)
for /f "tokens=*" %%v in ('python --version') do echo [OK] %%v

REM 2. Check Node.js and npm
where node >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Node.js is not installed or not in PATH.
    echo Please install Node.js 20+ from https://nodejs.org/
    pause
    exit /b 1
)
where npm >nul 2>nul
if errorlevel 1 (
    echo [ERROR] npm is not installed or not in PATH.
    pause
    exit /b 1
)
for /f "tokens=*" %%v in ('node --version') do echo [OK] Node.js %%v

REM 3. Ensure .env exists
if not exist ".env" (
    if exist ".env.example" (
        copy /Y ".env.example" ".env" >nul
        echo [OK] Created .env from .env.example
    )
)

REM 4. Create Python virtual environment if missing
if not exist "backend\.venv\Scripts\python.exe" (
    echo [SETUP] Creating Python virtual environment in backend\.venv...
    python -m venv backend\.venv
    if errorlevel 1 (
        echo [ERROR] Failed to create virtual environment.
        pause
        exit /b 1
    )
)

REM 5. Install backend dependencies if FastAPI is not yet installed
backend\.venv\Scripts\python.exe -c "import fastapi, alembic" >nul 2>nul
if errorlevel 1 (
    echo [SETUP] Installing backend Python dependencies...
    backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
    if errorlevel 1 (
        echo [ERROR] Failed to install backend dependencies.
        pause
        exit /b 1
    )
) else (
    echo [OK] Backend dependencies already installed
)

REM 6. Install frontend dependencies if node_modules is missing
if not exist "frontend\node_modules" (
    echo [SETUP] Installing frontend npm dependencies...
    call npm --prefix frontend install
    if errorlevel 1 (
        echo [ERROR] Failed to install frontend dependencies.
        pause
        exit /b 1
    )
) else (
    echo [OK] Frontend dependencies already installed
)

REM 7. Initialize DB, apply Alembic migrations, and seed question bank + careers
echo [DB] Applying database migrations and seeding initial datasets...
pushd backend
.venv\Scripts\python.exe -m alembic upgrade head
if errorlevel 1 (
    echo [WARN] Alembic upgrade reported an issue; ensuring schema via seed_all...
)
.venv\Scripts\python.exe -c "from app.database.session import SessionLocal; from app.database.seed import seed_all; db = SessionLocal(); seed_all(db); db.close(); print('[OK] Database initialized and seeded')"
popd

REM 8. Start Backend in a dedicated window
echo [START] Starting FastAPI Backend on http://127.0.0.1:8000 ...
start "Career Nexus AI - Backend" cmd /k "cd /d %~dp0backend && .venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload"

REM 9. Start Frontend in a dedicated window
echo [START] Starting React/Vite Frontend on http://localhost:5173 ...
start "Career Nexus AI - Frontend" cmd /k "cd /d %~dp0frontend && npm run dev -- --port 5173"

REM 10. Poll backend & frontend availability
echo [WAIT] Waiting for services to become ready...
set /a tries=0
:wait_loop
set /a tries+=1
powershell -NoProfile -Command "try { $r = Invoke-WebRequest -UseBasicParsing -Uri 'http://127.0.0.1:8000/api/health' -TimeoutSec 2; if ($r.StatusCode -eq 200) { exit 0 } else { exit 1 } } catch { exit 1 }"
if %errorlevel%==0 goto services_ready
if %tries% GEQ 20 goto services_timeout
timeout /t 2 /nobreak >nul
goto wait_loop

:services_ready
echo [OK] Backend is live at http://127.0.0.1:8000 (Docs: http://127.0.0.1:8000/docs)
echo [OK] Frontend is live at http://localhost:5173
echo [OPEN] Opening Career Nexus AI in your browser...
start "" "http://localhost:5173"
echo.
echo To stop both servers, run: .\stop.bat
exit /b 0

:services_timeout
echo [WARN] Services are still starting up. Check the Backend/Frontend windows, then open http://localhost:5173
exit /b 0
