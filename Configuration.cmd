@echo off
setlocal
cd /d "%~dp0"
if exist "runtime\python.exe" (
  "runtime\python.exe" setup_vector.py config
  pause
  exit /b
)
where py >nul 2>&1
if errorlevel 1 (
  python setup_vector.py config
) else (
  py -3 setup_vector.py config
)
if errorlevel 1 echo Check the error above. Use 64-bit Python 3.12 or 3.13.
pause
