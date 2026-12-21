@echo off
setlocal
cd /d "%~dp0"
setlocal EnableDelayedExpansion
set /p VECTOR_VERSION=<VERSION.txt
echo VECTOR LIVE !VECTOR_VERSION!   /   Unofficial Star Citizen companion
endlocal
echo Read README.txt and CIG-LICENSE.txt before setup.
echo Opening Control Center in Chrome. Keep this console open.
set "args="

set "native=--native"
set "exe=.venv\Scripts\python.exe"
if exist "%exe%" goto deps
echo First run creates .venv in this directory and installs Python dependencies from PyPI.
py -3 -m venv .venv
if not exist "%exe%" python -m venv .venv
if not exist "%exe%" goto fail
:deps
"%exe%" upgrade3112.py
"%exe%" -c "import audioop,cryptography,bridge,hid,sounddevice,win32com.client,pygame" 2>nul
if not errorlevel 1 goto window
"%exe%" -m pip install --only-binary=:all: -r requirements.txt
if errorlevel 1 goto fail
:window
"%exe%" -c "import vosk" 2>nul
if not errorlevel 1 goto voice
echo Installing the local wake word engine...
"%exe%" -m pip install --only-binary=:all: --no-binary=srt "vosk==0.3.45"
if errorlevel 1 echo Wake word install failed. F9 push-to-talk is still available.
:voice
if not exist "voices\en_US-lessac-medium.onnx" if not exist ".venv\system-voice" echo Optional neural voice installer available via Install-Voice.cmd.
:nativecheck
if not defined native goto launch
"%exe%" -c "from PySide6.QtTest import QTest; from PySide6.QtWebEngineWidgets import QWebEngineView" 2>nul
if not errorlevel 1 goto launch
echo Installing Qt window support. This is a large download.
"%exe%" -m pip install --only-binary=:all: "PySide6>=6.8,<7"
if errorlevel 1 goto fail
:launch
"%exe%" bridge.py %native% %args%
if "%errorlevel%"=="33" (
 if defined args (set "args=") else (set "args=--replay")
 goto launch
)
if errorlevel 1 goto fail
exit /b
:fail
echo Check the message above. Use 64-bit Python 3.12 or 3.13 and extract the ZIP first.
echo If Chrome did not open, use the private Control Center URL printed above.
pause
exit /b 1
