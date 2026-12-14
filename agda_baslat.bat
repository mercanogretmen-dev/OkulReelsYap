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
echo   Okul Reels Studyosu (Yerel Ag Paylasimi) Baslatiliyor...
echo   Bu Bilgisayar : http://localhost:8000
echo   Okul Agi / Wi-Fi: http://%IP%:8000
echo ============================================================
start "" http://localhost:8000
".venv\Scripts\python.exe" -m uvicorn web.backend.app:app --host 0.0.0.0 --port 8000
pause
