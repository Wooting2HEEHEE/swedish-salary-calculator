@echo off
setlocal enabledelayedexpansion

REM Check if Python is installed
python --version >nul 2>&1
if %ERRORLEVEL% neq 0 (
    echo Python is not installed or not in PATH. Please install Python 3.7 or later.
    pause
    exit /b 1
)

REM Check if pip is installed
pip --version >nul 2>&1
if %ERRORLEVEL% neq 0 (
    echo pip is not installed. Please make sure pip is installed with your Python installation.
    pause
    exit /b 1
)

echo Installing required packages...
pip install pyinstaller customtkinter tkcalendar pyperclip

if %ERRORLEVEL% neq 0 (
    echo Failed to install required packages.
    pause
    exit /b 1
)

echo Creating build directory...
if not exist "build" mkdir build

REM Create the spec file for PyInstaller
echo Creating PyInstaller spec file...
echo import sys > "build\NettoCalc.spec"
echo from PyInstaller.utils.hooks import collect_data_files, collect_submodules >> "build\NettoCalc.spec"
echo 

echo a = Analysis( ^
    ['pylon.py'], ^
    pathex=[], ^
    binaries=[], ^
    datas=[], ^
    hiddenimports=collect_submodules('customtkinter') + collect_submodules('PIL'), ^
    hookspath=[], ^
    hooksconfig={}, ^
    excludes=[], ^
    win_no_prefer_redirects=False, ^
    win_private_assemblies=False, ^
    cipher=block_cipher, ^
    noarchive=False ^
) >> "build\NettoCalc.spec"

echo pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher) >> "build\NettoCalc.spec"

echo exe = EXE( ^
    pyz, ^
    a.scripts, ^
    a.binaries, ^
    a.zipfiles, ^
    a.datas, ^
    [], ^
    name='NettoCalc', ^
    debug=False, ^
    bootloader_ignore_signals=False, ^
    strip=False, ^
    upx=True, ^
    upx_exclude=[], ^
    runtime_tmpdir=None, ^
    console=False, ^
    disable_windowed_traceback=False, ^
    target_arch=None, ^
    codesign_identity=None, ^
    entitlements_file=None, ^
    icon='icon.ico' ^
) >> "build\NettoCalc.spec"

echo Building NettoCalc...
pyinstaller --clean --noconfirm "build\NettoCalc.spec"

if %ERRORLEVEL% neq 0 (
    echo Build failed.
    pause
    exit /b 1
)

REM Create the final output directory
echo Creating distribution package...
if not exist "dist\NettoCalc" mkdir "dist\NettoCalc"

REM Copy necessary files
xcopy /Y /E /I "dist\pylon" "dist\NettoCalc"
copy "pylon.py" "dist\NettoCalc\pylon.py"
if exist "icon.ico" copy "icon.ico" "dist\NettoCalc\"

REM Create a batch file to run the application
echo @echo off > "dist\NettoCalc\Run_NettoCalc.bat"
echo start "" "%~dp0pylon.exe" >> "dist\NettoCalc\Run_NettoCalc.bat"

echo Creating ZIP archive...
cd dist
powershell -command "Compress-Archive -Path 'NettoCalc' -DestinationPath 'NettoCalc.zip' -Force"
cd ..

echo.
echo ===============================================
echo Build completed successfully!
echo The application is available in the 'dist' folder.
echo 1. dist\NettoCalc - The application folder
echo 2. dist\NettoCalc.zip - Zipped distribution
echo.
echo Run 'Run_NettoCalc.bat' to start the application.
echo ===============================================

pause
