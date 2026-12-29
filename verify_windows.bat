@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Run setup_windows.bat first.
    exit /b 1
)
set "PYTHONPATH=%CD%\backend"
".venv\Scripts\python.exe" scripts\verify.py
if errorlevel 1 exit /b 1
echo Verification complete. Actual offline evidence saved in reports.
echo Hosted model comparisons require your own configured provider key.
exit /b 0
