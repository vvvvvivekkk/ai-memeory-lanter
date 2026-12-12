@echo off
REM ============================================================
REM  AI Memory Lantern - check that everything needed is ready
REM  Double-click any time. It only CHECKS, it changes nothing.
REM ============================================================
setlocal EnableDelayedExpansion
chcp 65001 >nul
cd /d "%~dp0"
set PROBLEMS=0
echo.
echo  ==== AI Memory Lantern - setup check ====
echo.

REM ---- 1. Python
where python >nul 2>nul
if errorlevel 1 (
  echo [X] Python ............ NOT FOUND  - install 3.11/3.12 from python.org, tick "Add to PATH"
  set /a PROBLEMS+=1
) else (
  for /f "tokens=2" %%v in ('python --version 2^>^&1') do echo [OK] Python ........... %%v
)

REM ---- 2. Project virtual environment + packages
if exist backend\venv\Scripts\python.exe (
  backend\venv\Scripts\python.exe -c "import fastapi, uvicorn, faster_whisper, cv2, PIL, edge_tts, opencc" >nul 2>nul
  if errorlevel 1 (
    echo [X] Python packages ... MISSING   - run setup.bat  ^(or: pip install -r backend\requirements.txt^)
    set /a PROBLEMS+=1
  ) else (
    echo [OK] Python packages .. installed in backend\venv
  )
) else (
  echo [X] backend\venv ...... NOT FOUND  - run setup.bat
  set /a PROBLEMS+=1
)

REM ---- 3. FFmpeg
where ffmpeg >nul 2>nul
if errorlevel 1 (
  echo [X] FFmpeg ............ NOT FOUND  - winget install Gyan.FFmpeg  ^(then open a new window^)
  set /a PROBLEMS+=1
) else (
  echo [OK] FFmpeg ........... found
)

REM ---- 4. Ollama + story model
set "OLLAMA_EXE="
where ollama >nul 2>nul && set "OLLAMA_EXE=ollama"
if not defined OLLAMA_EXE if exist "%LOCALAPPDATA%\Programs\Ollama\ollama.exe" set "OLLAMA_EXE=%LOCALAPPDATA%\Programs\Ollama\ollama.exe"
if not defined OLLAMA_EXE (
  echo [X] Ollama ............ NOT FOUND  - double-click install_ollama.bat
  set /a PROBLEMS+=1
) else (
  "!OLLAMA_EXE!" list 2>nul | find /i "qwen2.5:3b" >nul
  if errorlevel 1 (
    "!OLLAMA_EXE!" list 2>nul | find ":" >nul
    if errorlevel 1 (
      echo [WARN] Ollama ............ installed, but not running or no model - run install_ollama.bat
      set /a PROBLEMS+=1
    ) else (
      echo [OK] Ollama ........... running ^(qwen2.5:3b not found, another model will be used^)
    )
  ) else (
    echo [OK] Ollama ........... qwen2.5:3b ready
  )
)

REM ---- 5. Whisper speech model downloaded?
if exist backend\venv\Scripts\python.exe (
  backend\venv\Scripts\python.exe -c "from faster_whisper import WhisperModel as W; W('small', device='cpu', compute_type='int8', local_files_only=True)" >nul 2>nul
  if errorlevel 1 (
    echo [WARN] Whisper model ..... small not downloaded yet - cd backend, venv\Scripts\activate, python download_models.py
  ) else (
    echo [OK] Whisper model .... small downloaded
  )
)

REM ---- 6. Frontend built?
if exist frontend\dist\index.html (
  echo [OK] Frontend ......... built ^(frontend\dist^)
) else (
  echo [X] Frontend .......... NOT BUILT - cd frontend, npm install, npm run build
  set /a PROBLEMS+=1
)

REM ---- 7. Free disk space on C:
for /f %%g in ('powershell -NoProfile -Command "[math]::Floor((Get-PSDrive C).Free/1GB)"') do set FREEGB=%%g
if defined FREEGB (
  if !FREEGB! LSS 10 (
    echo [WARN] Disk C: ........... only !FREEGB! GB free - free up to 15 GB or Whisper may fail
    set /a PROBLEMS+=1
  ) else (
    echo [OK] Disk C: .......... !FREEGB! GB free
  )
)

REM ---- 8. Port 8000 free?
netstat -ano | find ":8000 " | find "LISTENING" >nul
if errorlevel 1 (
  echo [OK] Port 8000 ........ free
) else (
  echo [i] Port 8000 ........ in use - the app is probably already running ^(http://localhost:8000^)
)

echo.
if !PROBLEMS! EQU 0 (
  echo  All good. Double-click run.bat to start.
) else (
  echo  !PROBLEMS! thing^(s^) to fix - see the [X] / [WARN] lines above.
)
echo.
pause
