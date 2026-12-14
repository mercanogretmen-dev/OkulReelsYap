@echo off
chcp 65001 >nul
cd /d "%~dp0"
for /f "tokens=2 delims=:" %%a in ('ipconfig ^| findstr /i "IPv4"') do (
    set "IP=%%a"
    goto :found
)
:found
set "IP=%IP: =%"
echo ============================================================
echo   Okul Reels Studyosu (Ag Paylasimi) Arka Planda Baslatildi
echo   Bu Bilgisayar : http://localhost:8000
echo   Okul Agi / Wi-Fi: http://%IP%:8000
echo ============================================================
start "" ".venv\Scripts\pythonw.exe" "desktop_app.py" --ag
timeout /t 4 >nul
