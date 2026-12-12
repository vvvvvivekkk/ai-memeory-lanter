@echo off
REM ============================================================
REM  AI Memory Lantern - one-time setup for Windows
REM  Double-click this file. Takes 5-15 minutes the first time.
REM ============================================================
setlocal
cd /d "%~dp0"
chcp 65001 >nul
echo.
echo  ==== AI Memory Lantern setup ====
echo.

REM ---------- 1. Python ----------
set PY=
where py >nul 2>nul && set PY=py -3
if "%PY%"=="" ( where python >nul 2>nul && set PY=python )
if "%PY%"=="" (
  echo [X] Python not found. Install Python 3.11 or 3.12 from https://www.python.org/downloads/
  echo     IMPORTANT: tick "Add python.exe to PATH" during install. Then run setup.bat again.
  pause & exit /b 1
)
echo [1/6] Python found:
%PY% --version

REM ---------- 2. FFmpeg ----------
where ffmpeg >nul 2>nul
if errorlevel 1 (
  echo [2/6] FFmpeg not found - installing with winget...
  winget install --id Gyan.FFmpeg -e --accept-source-agreements --accept-package-agreements
  echo.
  echo     FFmpeg installed. CLOSE this window and run setup.bat again so Windows sees it.
  pause & exit /b 1
)
echo [2/6] FFmpeg found.

REM ---------- 3. Backend venv + packages ----------
echo [3/6] Installing Python packages (backend)...
cd backend
if not exist venv ( %PY% -m venv venv )
call venv\Scripts\activate.bat
python -m pip install --upgrade pip >nul
pip install -r requirements.txt
if errorlevel 1 ( echo [X] pip install failed - see errors above. & pause & exit /b 1 )
if not exist .env ( copy .env.example .env >nul & echo     Created backend\.env )

REM ---------- 4. Whisper speech model ----------
echo [4/6] Downloading the Whisper speech model (first time only)...
python download_models.py
cd ..

REM ---------- 5. Frontend ----------
where npm >nul 2>nul
if errorlevel 1 (
  echo [X] Node.js not found. Install the LTS version from https://nodejs.org then run setup.bat again.
  pause & exit /b 1
)
echo [5/6] Installing and building the frontend...
cd frontend
call npm install --no-audit --no-fund
call npm run build
if errorlevel 1 ( echo [X] Frontend build failed - see errors above. & pause & exit /b 1 )
cd ..

REM ---------- 6. Done ----------
echo.
echo [6/6] Setup complete!
echo.
echo  Next:
echo    1. double-click install_ollama.bat  (story AI, 1.9 GB, one time)
echo    2. double-click run.bat             (opens http://localhost:8000)
echo  Problems? double-click check_setup.bat
echo.
pause
