@echo off
setlocal
cd /d "%~dp0"
if exist "runtime\python.exe" (
  "runtime\python.exe" install_voice.py
  pause
  exit /b
)
".venv\Scripts\python.exe" -m pip install --only-binary=:all: "piper-tts==1.9.2" && ".venv\Scripts\python.exe" install_voice.py
pause
