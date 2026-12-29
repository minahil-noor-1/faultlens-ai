@echo off
setlocal EnableExtensions
cd /d "%~dp0"
title FaultLens AI Setup
echo =====================================================
echo FaultLens AI - Windows setup
echo =====================================================
if not exist "backend\requirements.txt" (
    echo ERROR: Extract the complete archive into this folder.
    goto :fail
)
where py >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python launcher py not found. Install Python 3.13 and reopen VS Code.
    goto :fail
)
py -3.13 --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python 3.13 not detected. This setup targets your confirmed Python 3.13 environment.
    goto :fail
)
if not exist ".venv\Scripts\python.exe" (
    echo Creating project virtual environment...
    py -3.13 -m venv .venv
    if errorlevel 1 goto :fail
)
echo Installing backend dependencies...
".venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 goto :fail
".venv\Scripts\python.exe" -m pip install -r backend\requirements.txt
if errorlevel 1 goto :fail
if not exist ".env" copy /Y ".env.example" ".env" >nul
echo Installing frontend dependencies...
where npm.cmd >nul 2>&1
if errorlevel 1 (
    echo ERROR: Node.js/npm not found. Reopen the terminal after installation.
    goto :fail
)
pushd frontend
call npm.cmd ci --no-audit --no-fund
if errorlevel 1 (
    popd
    goto :fail
)
call npm.cmd run build
if errorlevel 1 (
    popd
    goto :fail
)
popd
echo Initializing local database and checking imports...
set "PYTHONPATH=%CD%\backend"
".venv\Scripts\python.exe" -c "from app.main import app; print('Backend ready:', app.title)"
if errorlevel 1 goto :fail
echo.
echo SUCCESS. Run run_windows.bat. To test everything, run verify_windows.bat.
echo The default mode requires no API key. See README.md for cloud configuration.
exit /b 0
:fail
echo.
echo Setup failed. Read the error above; no success was assumed.
exit /b 1
