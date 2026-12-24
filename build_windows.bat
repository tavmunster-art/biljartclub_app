@echo off
setlocal

cd /d "%~dp0"

python -m PyInstaller --version >nul 2>&1 || (
    echo PyInstaller is required in the active Python environment. Install it with: python -m pip install pyinstaller
    exit /b 1
)

if not defined ISCC_CMD (
    set "ISCC_CMD=iscc"
    where iscc >nul 2>&1 || (
        if exist "%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe" (
            set "ISCC_CMD=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
        ) else if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" (
            set "ISCC_CMD=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
        ) else (
            echo Inno Setup Compiler is required.
            exit /b 1
        )
    )
)

if not exist "app\templates" (
    echo Application source was not found.
    exit /b 1
)

if exist "installer\BiljartClubAppSetup.exe" (
    echo installer\BiljartClubAppSetup.exe already exists. Move it before building again.
    exit /b 1
)
if exist "installer\BiljartToernooiAppSetup.exe" (
    echo installer\BiljartToernooiAppSetup.exe already exists. Move it before building again.
    exit /b 1
)

set "BUILD_ROOT=%TEMP%\BiljartAppsBuild_%RANDOM%_%RANDOM%"
if exist "%BUILD_ROOT%" (
    echo Temporary build folder already exists: %BUILD_ROOT%
    exit /b 1
)
mkdir "%BUILD_ROOT%" || exit /b 1
set "BILJART_BUILD_DIST=%BUILD_ROOT%\dist"
echo Temporary build files: %BUILD_ROOT%

set "BILJART_BUILD_VARIANT=club"
python -m PyInstaller --noconfirm --distpath "%BILJART_BUILD_DIST%" --workpath "%BUILD_ROOT%\work" BiljartclubApp.spec || exit /b 1
copy /y setup_windows.ps1 "%BILJART_BUILD_DIST%\BiljartClubApp\setup_windows.ps1" >nul || exit /b 1

set "BILJART_BUILD_VARIANT=tournament"
python -m PyInstaller --noconfirm --distpath "%BILJART_BUILD_DIST%" --workpath "%BUILD_ROOT%\work" BiljartclubApp.spec || exit /b 1
copy /y setup_windows.ps1 "%BILJART_BUILD_DIST%\BiljartToernooiApp\setup_windows.ps1" >nul || exit /b 1

"%ISCC_CMD%" /DStandaloneClub=1 installer.iss || exit /b 1
"%ISCC_CMD%" /DStandaloneTournament=1 installer.iss || exit /b 1

echo Windows installers created: installer\BiljartClubAppSetup.exe and installer\BiljartToernooiAppSetup.exe
echo Temporary build files can be removed from %BUILD_ROOT%
endlocal
