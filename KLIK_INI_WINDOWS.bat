@echo off
cd /d "%~dp0"
echo ========================================================
echo   ArtBola v26 - Download Otomatis Logo Asli Klub & Liga
echo   Sumber: https://football-logos.cc/ (All Football Logos)
echo ========================================================
echo.

where python >nul 2>&1
if %errorlevel%==0 (
    echo [INFO] Menjalankan download_logos.py ...
    python download_logos.py
    goto :done
)

where py >nul 2>&1
if %errorlevel%==0 (
    echo [INFO] Menjalankan download_logos.py via py ...
    py download_logos.py
    goto :done
)

echo [INFO] Python tidak ditemukan, menjalankan PowerShell downloader...
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0download_logos.ps1"

:done
echo.
pause
