@echo off
setlocal enabledelayedexpansion

echo Installing required packages if not already installed...
pip install pyinstaller pywin32

if not exist "icon.ico" (
    echo Creating icon...
    if exist "create_icon.py" (
        python create_icon.py
    ) else (
        echo Error: create_icon.py not found. Using default icon.
    )
)

echo Building SalaryCalc executable...
pyinstaller --noconfirm --onefile --windowed --icon=icon.ico --name SalaryCalc pylon.py

if %ERRORLEVEL% NEQ 0 (
    echo Error during build process.
    exit /b %ERRORLEVEL%
)

echo Creating distribution package...
mkdir "dist\SalaryCalc" 2>nul
copy "dist\SalaryCalc.exe" "dist\SalaryCalc\SalaryCalc.exe"
copy "icon.ico" "dist\SalaryCalc\SalaryCalc.ico"

:: Create a README file
echo # SalaryCalc - Lönräknare> "dist\SalaryCalc\README.txt"
echo.>> "dist\SalaryCalc\README.txt"
echo Detta är en portabel applikation för att beräkna lön med OB-tillägg.>> "dist\SalaryCalc\README.txt"
echo.>> "dist\SalaryCalc\README.txt"
echo För att använda:>> "dist\SalaryCalc\README.txt"
echo 1. Dubbelklicka på SalaryCalc.exe>> "dist\SalaryCalc\README.txt"
echo 2. Fyll i dina pass och raster>> "dist\SalaryCalc\README.txt"
echo 3. Spara dina uppgifter med knappen "Spara" uppe till vänster>> "dist\SalaryCalc\README.txt"

:: Create a ZIP file
powershell -Command "if (Test-Path 'dist\SalaryCalc_Portable.zip') { Remove-Item 'dist\SalaryCalc_Portable.zip' }; Compress-Archive -Path 'dist\SalaryCalc\*' -DestinationPath 'dist\SalaryCalc_Portable.zip' -Force"

echo.
echo =================================================
echo Build completed successfully!
echo The executable is in the 'dist\SalaryCalc' folder.
echo A portable ZIP package has been created as 'dist\SalaryCalc_Portable.zip'.
echo =================================================

pause
