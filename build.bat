@echo off
set REPO_ROOT=%~dp0
pushd %REPO_ROOT%

REM Locate Inno Setup compiler (ISCC.exe).
set ISCC_PATH=
dir "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" >nul 2>&1
if not errorlevel 1 set ISCC_PATH=C:\Program Files (x86)\Inno Setup 6\ISCC.exe
dir "C:\Program Files\Inno Setup 6\ISCC.exe" >nul 2>&1
if not errorlevel 1 set ISCC_PATH=C:\Program Files\Inno Setup 6\ISCC.exe
dir "C:\Program Files (x86)\Inno Setup 5\ISCC.exe" >nul 2>&1
if not errorlevel 1 set ISCC_PATH=C:\Program Files (x86)\Inno Setup 5\ISCC.exe
dir "C:\Program Files\Inno Setup 5\ISCC.exe" >nul 2>&1
if not errorlevel 1 set ISCC_PATH=C:\Program Files\Inno Setup 5\ISCC.exe

if "%ISCC_PATH%"=="" goto no_iscc
echo Using Inno Setup at: %ISCC_PATH%
goto build

:no_iscc
echo ERROR: Inno Setup compiler (ISCC.exe) not found.
echo        Install it: choco install innosetup -y
popd
exit /b 1

:build
taskkill /f /im liberation_main.exe >nul 2>&1
timeout /t 2 >nul
if exist "%REPO_ROOT%build" rmdir /s /q "%REPO_ROOT%build"
if exist "%REPO_ROOT%dist" rmdir /s /q "%REPO_ROOT%dist"

cd /d "%REPO_ROOT%client"
call npm run build
if errorlevel 1 goto react_fail

cd /d "%REPO_ROOT%"
"%REPO_ROOT%venv\Scripts\python.exe" -m PyInstaller pyinstaller.spec --clean
if errorlevel 1 goto pyinstaller_fail

if exist "%REPO_ROOT%config.json" (
    if not exist "%REPO_ROOT%dist\dcs_liberation" mkdir "%REPO_ROOT%dist\dcs_liberation"
    copy /y "%REPO_ROOT%config.json" "%REPO_ROOT%dist\dcs_liberation\config.json" >nul
)

cd /d "%REPO_ROOT%installer"
"%ISCC_PATH%" dcs_liberation.iss
if errorlevel 1 goto iscc_fail

echo.
echo ========================================================================
echo BUILD COMPLETE
echo   Exe:       %REPO_ROOT%build\dcs_liberation\liberation_main.exe
echo   Installer: %REPO_ROOT%dist\dcs_liberation.exe
echo ========================================================================
popd
exit /b 0

:react_fail
echo ERROR: React client build failed.
popd
exit /b 1

:pyinstaller_fail
echo ERROR: PyInstaller build failed.
popd
exit /b 1

:iscc_fail
echo ERROR: Inno Setup build failed.
popd
exit /b 1
