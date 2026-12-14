@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ============================================
echo   Okul Reels Studyosu Baslatiliyor...
echo   Adres: http://localhost:8000
echo ============================================
start "" http://localhost:8000
".venv\Scripts\python.exe" -m uvicorn web.backend.app:app --host 127.0.0.1 --port 8000
pause
