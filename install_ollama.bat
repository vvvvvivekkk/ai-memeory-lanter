@echo off
REM ============================================================
REM  AI Memory Lantern - install Ollama (free, offline story AI)
REM  Double-click once. Downloads Ollama + the qwen2.5:3b model
REM  (about 1.9 GB). After this the AI works with no internet.
REM ============================================================
chcp 65001 >nul
cd /d "%~dp0"
echo.
echo  ==== Installing the local story AI (Ollama + qwen2.5:3b) ====
echo.

set "OLLAMA_EXE=ollama"
where ollama >nul 2>nul
if errorlevel 1 (
  if exist "%LOCALAPPDATA%\Programs\Ollama\ollama.exe" (
    set "OLLAMA_EXE=%LOCALAPPDATA%\Programs\Ollama\ollama.exe"
  ) else (
    echo [1/3] Installing Ollama with winget...
    winget install --id Ollama.Ollama -e --accept-source-agreements --accept-package-agreements
    if exist "%LOCALAPPDATA%\Programs\Ollama\ollama.exe" (
      set "OLLAMA_EXE=%LOCALAPPDATA%\Programs\Ollama\ollama.exe"
    ) else (
      echo.
      echo [X] Automatic install did not work. Opening the download page -
      echo     install Ollama from there, then double-click this file again.
      start https://ollama.com/download/windows
      pause & exit /b 1
    )
  )
) else (
  echo [1/3] Ollama is already installed.
)

echo [2/3] Starting Ollama...
tasklist /fi "imagename eq ollama.exe" | find /i "ollama.exe" >nul
if errorlevel 1 ( start "Ollama" /min "%OLLAMA_EXE%" serve )
timeout /t 6 >nul

echo [3/3] Downloading the qwen2.5:3b model (1.9 GB, only the first time)...
"%OLLAMA_EXE%" pull qwen2.5:3b
if errorlevel 1 ( echo [X] Download failed - check the internet and run this file again. & pause & exit /b 1 )

echo.
echo  Testing the AI...
"%OLLAMA_EXE%" run qwen2.5:3b "Say hello to a grandmother in one short sentence of Traditional Chinese."
echo.
echo  ==== Done! The story AI is ready. ====
echo  Now double-click run.bat (close the old server window first).
echo.
pause
