@echo off
setlocal enabledelayedexpansion

echo Installing required packages...
pip install pyinstaller pywin32

if not exist "icon.ico" (
    echo Creating icon...
    python create_icon.py
)

echo Building OATNAKD executable...
pyinstaller --noconfirm --onefile --windowed --icon=icon.ico --name OATNAKD pylon.py

if %ERRORLEVEL% NEQ 0 (
    echo Error during build process.
    exit /b %ERRORLEVEL%
)

echo Creating distribution package...
if not exist "dist\OATNAKD" mkdir "dist\OATNAKD"
copy "dist\OATNAKD.exe" "dist\OATNAKD\OATNAKD.exe"
copy "icon.ico" "dist\OATNAKD\OATNAKD.ico"

:: Create a README file
echo # OATNAKD - Lönräknare> "dist\OATNAKD\README.txt"
echo.>> "dist\OATNAKD\README.txt"
echo Detta är en portabel applikation för att beräkna lön med OB-tillägg.>> "dist\OATNAKD\README.txt"
echo.>> "dist\OATNAKD\README.txt"
echo För att använda:>> "dist\OATNAKD\README.txt"
echo 1. Dubbelklicka på OATNAKD.exe>> "dist\OATNAKD\README.txt"
echo 2. Fyll i dina pass och raster>> "dist\OATNAKD\README.txt"
echo 3. Spara dina uppgifter med knappen "Spara" uppe till vänster>> "dist\OATNAKD\README.txt"

:: Create a ZIP file
powershell -Command "Compress-Archive -Path 'dist\OATNAKD\*' -DestinationPath 'dist\OATNAKD_Portable.zip' -Force"

echo.
echo =================================================
echo Build completed successfully!
echo The executable is in the 'dist\OATNAKD' folder.
echo A portable ZIP package has been created as 'dist\OATNAKD_Portable.zip'.
echo =================================================

pause
