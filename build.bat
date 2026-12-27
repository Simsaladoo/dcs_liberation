@ECHO OFF
setlocal enabledelayedexpansion

REM =========================================================================
REM build.bat - Build DCS Liberation release
REM
REM Steps:
REM   1. Build the React frontend client
REM   2. Package the Python app with PyInstaller
REM   3. Build the Inno Setup installer
REM =========================================================================

pushd %~dp0
set REPO_ROOT=%~dp0

REM -----------------------------------------------------------------------
REM Prerequisite checks
REM -----------------------------------------------------------------------
if not exist "%REPO_ROOT%venv\Scripts\python.exe" (
    echo ERROR: venv Python not found at %REPO_ROOT%venv\Scripts\python.exe
    echo        Run: python -m venv venv && venv\Scripts\pip install -r requirements.txt
    popd
    exit /b 1
)

where npm >nul 2>nul
if errorlevel 1 (
    echo ERROR: npm not found on PATH. Install Node.js from https://nodejs.org/
    popd
    exit /b 1
)

if not exist "%REPO_ROOT%installer\ISCC.exe" (
    echo ERROR: Inno Setup compiler not found at %REPO_ROOT%installer\ISCC.exe
    popd
    exit /b 1
)

REM -----------------------------------------------------------------------
REM Step 0: Clean previous build artifacts
REM -----------------------------------------------------------------------
echo [0/4] Cleaning previous build artifacts...
REM Kill any running Liberation instance so its files aren't locked during cleanup.
taskkill /f /im liberation_main.exe >nul 2>&1
timeout /t 2 >nul
if exist "%REPO_ROOT%build" rmdir /s /q "%REPO_ROOT%build"
if exist "%REPO_ROOT%dist" rmdir /s /q "%REPO_ROOT%dist"

REM -----------------------------------------------------------------------
REM Step 1: Build the React frontend client
REM -----------------------------------------------------------------------
echo [1/4] Building React frontend client...
cd /d "%REPO_ROOT%client"
call npm run build
if errorlevel 1 (
    echo ERROR: React client build failed.
    popd
    exit /b 1
)

REM -----------------------------------------------------------------------
REM Step 2: Package with PyInstaller
REM -----------------------------------------------------------------------
echo [2/4] Packaging with PyInstaller...
cd /d "%REPO_ROOT%"
call "%REPO_ROOT%venv\Scripts\python.exe" -m PyInstaller pyinstaller.spec --clean
if errorlevel 1 (
    echo ERROR: PyInstaller build failed.
    popd
    exit /b 1
)

REM Ensure config.json is present next to the built exe (read at runtime
REM by liberation_install.py to locate DCS install / saved games dirs).
if exist "%REPO_ROOT%config.json" (
    if not exist "%REPO_ROOT%dist\dcs_liberation" mkdir "%REPO_ROOT%dist\dcs_liberation"
    copy /y "%REPO_ROOT%config.json" "%REPO_ROOT%dist\dcs_liberation\config.json" >nul
)

REM -----------------------------------------------------------------------
REM Step 3: Build the Inno Setup installer
REM -----------------------------------------------------------------------
echo [3/4] Building Inno Setup installer...
cd /d "%REPO_ROOT%installer"
call "%REPO_ROOT%installer\ISCC.exe" dcs_liberation.iss
if errorlevel 1 (
    echo ERROR: Inno Setup build failed.
    popd
    exit /b 1
)

REM -----------------------------------------------------------------------
REM Done
REM -----------------------------------------------------------------------
echo.
echo ========================================================================
echo BUILD COMPLETE
echo   Exe:       %REPO_ROOT%build\dcs_liberation\liberation_main.exe
echo   Installer: %REPO_ROOT%dist\dcs_liberation.exe
echo ========================================================================

popd
exit /b 0
