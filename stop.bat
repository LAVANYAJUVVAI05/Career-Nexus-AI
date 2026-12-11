@echo off
echo Stopping Career Nexus AI services...

REM Stop named launcher windows
taskkill /FI "WINDOWTITLE eq Career Nexus AI - Backend*" /T /F >nul 2>nul
taskkill /FI "WINDOWTITLE eq Career Nexus AI - Frontend*" /T /F >nul 2>nul

REM Fallback: stop any process listening on ports 8000 or 5173
powershell -NoProfile -Command "foreach ($p in 8000, 5173) { Get-NetTCPConnection -LocalPort $p -ErrorAction SilentlyContinue | Select-Object -ExpandProperty OwningProcess -Unique | ForEach-Object { Stop-Process -Id $_ -Force -ErrorAction SilentlyContinue } }"

echo Career Nexus AI services stopped.
