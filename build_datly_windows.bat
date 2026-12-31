@echo off
echo ============================================
echo   Building Datly Windows Installer (Setup)
echo ============================================
python -m PyInstaller --noconfirm --clean Datly.spec
if errorlevel 1 (
    echo [ERROR] PyInstaller build failed!
    pause
    exit /b 1
)

set ISCC="C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
if not exist %ISCC% set ISCC="C:\Program Files\Inno Setup 6\ISCC.exe"

if exist %ISCC% (
    %ISCC% installer_config.iss
    echo.
    echo [OK] Installer ready to send on WhatsApp: Output\Datly_Setup.exe
) else (
    echo [INFO] PyInstaller built dist\Datly\Datly.exe
    echo [INFO] Install Inno Setup 6 and compile installer_config.iss to produce Output\Datly_Setup.exe
)
pause
