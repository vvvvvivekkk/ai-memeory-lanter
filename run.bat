@echo off
REM ============================================================
REM  AI Memory Lantern - start the app (demo mode, one window)
REM  Opens http://localhost:8000 automatically.
REM ============================================================
cd /d "%~dp0backend"
chcp 65001 >nul
if not exist venv (
  echo Run setup.bat first.
  pause & exit /b 1
)
call venv\Scripts\activate.bat
REM start the local story AI (Ollama) if it is installed but not running
set "OLLAMA_EXE="
where ollama >nul 2>nul && set "OLLAMA_EXE=ollama"
if not defined OLLAMA_EXE if exist "%LOCALAPPDATA%\Programs\Ollama\ollama.exe" set "OLLAMA_EXE=%LOCALAPPDATA%\Programs\Ollama\ollama.exe"
if defined OLLAMA_EXE (
  tasklist /fi "imagename eq ollama.exe" | find /i "ollama.exe" >nul || start "Ollama" /min "%OLLAMA_EXE%" serve
) else (
  echo [!] Ollama not installed - double-click install_ollama.bat for the AI stories.
)
echo Checking Python packages...
pip install -q -r requirements.txt
start "" cmd /c "timeout /t 4 >nul & start http://localhost:8000"
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
pause
