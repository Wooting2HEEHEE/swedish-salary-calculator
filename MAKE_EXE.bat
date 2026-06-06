@echo off
setlocal enabledelayedexpansion

:: Set console title
title Building NettoCalc...

:: Check if Python is installed
python --version >nul 2>&1
if %ERRORLEVEL% neq 0 (
    echo [ERROR] Python is not installed or not in PATH.
    echo Please install Python 3.7 or later from https://www.python.org/downloads/
    echo Make sure to check "Add Python to PATH" during installation.
    pause
    exit /b 1
)

echo [1/5] Installing required packages...
pip install --upgrade pip
pip install pyinstaller customtkinter tkcalendar pyperclip pillow

if %ERRORLEVEL% neq 0 (
    echo [ERROR] Failed to install required packages.
    pause
    exit /b 1
)

:: Create icon if it doesn't exist
if not exist "icon.ico" (
    echo [2/5] Creating application icon...
    echo from PIL import Image, ImageDraw, ImageFont > create_icon_temp.py
    echo img = Image.new('RGBA', (256, 256), (0, 0, 0, 0)) >> create_icon_temp.py
    echo draw = ImageDraw.Draw(img) >> create_icon_temp.py
    echo draw.rounded_rectangle([10, 10, 246, 246], radius=40, fill='#2b8a3e') >> create_icon_temp.py
    echo try: >> create_icon_temp.py
    echo     font = ImageFont.truetype("arial.ttf", 100) >> create_icon_temp.py
    echo except: >> create_icon_temp.py
    echo     font = ImageFont.load_default() >> create_icon_temp.py
    echo draw.text((128, 128), "NC", fill='white', font=font, anchor="mm") >> create_icon_temp.py
    echo img.save('icon.ico', format='ICO', sizes=[(256, 256)]) >> create_icon_temp.py
    
    python create_icon_temp.py
    del create_icon_temp.py
) else (
    echo [2/5] Using existing icon.ico
)

echo [3/5] Creating build directory...
if not exist "build" mkdir build
if not exist "dist" mkdir dist

:: Create the spec file
echo [4/5] Creating PyInstaller spec file...
echo # -*- mode: python ; coding: utf-8 -*- > build\NettoCalc.spec
echo import sys > build\NettoCalc.spec
echo from PyInstaller.utils.hooks import collect_data_files, collect_submodules >> build\NettoCalc.spec
echo import os >> build\NettoCalc.spec
echo. >> build\NettoCalc.spec
echo block_cipher = None >> build\NettoCalc.spec
echo. >> build\NettoCalc.spec
echo a = Analysis( >> build\NettoCalc.spec
echo     ['pylon.py'], >> build\NettoCalc.spec
echo     pathex=[], >> build\NettoCalc.spec
echo     binaries=[], >> build\NettoCalc.spec
echo     datas=[ >> build\NettoCalc.spec
echo         ('scheman', 'scheman'), >> build\NettoCalc.spec
echo         ('*.json', '.'), >> build\NettoCalc.spec
echo         ('icon.ico', '.') >> build\NettoCalc.spec
echo     ], >> build\NettoCalc.spec
echo     hiddenimports=collect_submodules('customtkinter') + collect_submodules('PIL'), >> build\NettoCalc.spec
echo     hookspath=[], >> build\NettoCalc.spec
echo     hooksconfig={}, >> build\NettoCalc.spec
echo     excludes=[], >> build\NettoCalc.spec
echo     win_no_prefer_redirects=False, >> build\NettoCalc.spec
echo     win_private_assemblies=False, >> build\NettoCalc.spec
echo     cipher=block_cipher, >> build\NettoCalc.spec
echo     noarchive=False, >> build\NettoCalc.spec
echo ) >> build\NettoCalc.spec
echo pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher) >> build\NettoCalc.spec
echo exe = EXE( >> build\NettoCalc.spec
echo     pyz, >> build\NettoCalc.spec
echo     a.scripts, >> build\NettoCalc.spec
echo     a.binaries, >> build\NettoCalc.spec
echo     a.zipfiles, >> build\NettoCalc.spec
echo     a.datas, >> build\NettoCalc.spec
echo     [], >> build\NettoCalc.spec
echo     name='NettoCalc', >> build\NettoCalc.spec
echo     debug=False, >> build\NettoCalc.spec
echo     bootloader_ignore_signals=False, >> build\NettoCalc.spec
echo     strip=False, >> build\NettoCalc.spec
echo     upx=True, >> build\NettoCalc.spec
echo     upx_exclude=[], >> build\NettoCalc.spec
echo     runtime_tmpdir=None, >> build\NettoCalc.spec
echo     console=False, >> build\NettoCalc.spec
echo     disable_windowed_traceback=False, >> build\NettoCalc.spec
echo     target_arch=None, >> build\NettoCalc.spec
echo     codesign_identity=None, >> build\NettoCalc.spec
echo     entitlements_file=None, >> build\NettoCalc.spec
echo     icon='icon.ico' >> build\NettoCalc.spec
echo ) >> build\NettoCalc.spec

:: Build the application
echo [5/5] Building NettoCalc...
pyinstaller --clean --noconfirm build\NettoCalc.spec

if %ERRORLEVEL% neq 0 (
    echo [ERROR] Build failed. Check the error messages above.
    pause
    exit /b 1
)

:: Create a zip file
echo Creating distribution package...
cd dist
powershell -command "if (Test-Path 'NettoCalc.zip') { Remove-Item 'NettoCalc.zip' }"
powershell -command "Compress-Archive -Path 'NettoCalc' -DestinationPath 'NettoCalc.zip' -Force"
cd ..

echo.
echo ===============================================
echo BUILD COMPLETED SUCCESSFULLY!
echo ===============================================
echo.
echo The application has been built and is available in:
echo %CD%\dist\NettoCalc

echo.
echo To run the application:
echo 1. Go to %CD%\dist\NettoCalc

echo 2. Double-click on 'NettoCalc.exe'
echo    - OR -
echo    Run 'NettoCalc.exe' from the command line
echo.
echo A zip file has also been created at:
echo %CD%\dist\NettoCalc.zip
echo ===============================================
pause
