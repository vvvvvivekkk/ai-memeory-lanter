@echo off
REM ============================================================
REM  Developer mode: backend with auto-reload + Vite hot-reload frontend
REM  Edit code and see changes instantly at http://localhost:5173
REM ============================================================
cd /d "%~dp0"
start "Lantern backend" cmd /k "cd backend && venv\Scripts\activate.bat && python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000"
start "Lantern frontend" cmd /k "cd frontend && npm run dev"
timeout /t 6 >nul
start http://localhost:5173
