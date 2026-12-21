@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>&1
if errorlevel 1 (
  python setup_vector.py install
) else (
  py -3 setup_vector.py install
)
if errorlevel 1 echo Check the error above. Use 64-bit Python 3.12 or 3.13.
pause
