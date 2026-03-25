@echo off
chcp 65001 >nul
echo.
echo =========================================
echo   Cok Ajanli Yapay Zeka (CrewAI) - .exe
echo =========================================
echo.

echo [1/2] Bagimliliklar kontrol ediliyor...
pip install customtkinter pyinstaller crewai-tools python-dotenv --quiet

echo.
echo [2/2] .exe olusturuluyor (birkaç dakika surebilir)...
echo.

pyinstaller ^
    --onefile ^
    --windowed ^
    --name="CokAjanliYapayZeka" ^
    --collect-all customtkinter ^
    --collect-all anthropic ^
    --collect-all certifi ^
    --collect-all crewai ^
    --collect-all crewai_tools ^
    --hidden-import=PIL._tkinter_finder ^
    --hidden-import=backoff ^
    --hidden-import=json_repair ^
    --hidden-import=dotenv ^
    --add-data=".env.example;." ^
    main.py

echo.
if exist "dist\CokAjanliYapayZeka.exe" (
    echo =========================================
    echo   BASARILI!
    echo   dist\CokAjanliYapayZeka.exe hazir.
    echo   Yanina .env dosyanizi koyup calistirin.
    echo =========================================
) else (
    echo HATA: .exe olusturulamadi.
)
echo.
pause
