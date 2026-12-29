@echo off
setlocal
cd /d "%~dp0"
title FaultLens AI
if not exist ".venv\Scripts\python.exe" (
    echo Run setup_windows.bat first.
    exit /b 1
)
if not exist "frontend\dist\index.html" (
    echo Frontend build missing. Run setup_windows.bat first.
    exit /b 1
)
set "PYTHONPATH=%CD%\backend"
echo FaultLens UI: http://127.0.0.1:8010
echo API documentation: http://127.0.0.1:8010/docs
echo Keep this terminal open. Press Ctrl+C to stop.
".venv\Scripts\python.exe" scripts\launch.py
exit /b %ERRORLEVEL%
