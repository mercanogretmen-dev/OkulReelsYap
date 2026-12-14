@echo off
chcp 65001 >nul
setlocal EnableDelayedExpansion
cd /d "%~dp0"

echo ============================================================
echo   Okul Reels Studyosu - Tam Otomatik Kurulum
echo ============================================================
echo.

:: 1. Python 3.10+ kontrolu
echo [1/5] Python kontrol ediliyor...
set "PY_CMD=python"
where python >nul 2>&1
if errorlevel 1 (
    echo Python bulunamadi, WinGet ile Python 3.10 kuruluyor...
    winget install --id Python.Python.3.10 -e --accept-source-agreements --accept-package-agreements
    if exist "%LOCALAPPDATA%\Programs\Python\Python310\python.exe" (
        set "PY_CMD=%LOCALAPPDATA%\Programs\Python\Python310\python.exe"
    )
) else (
    echo Python hazir.
)

:: 2. Node.js kontrolu
echo.
echo [2/5] Node.js kontrol ediliyor...
set "NPM_CMD=npm.cmd"
where npm.cmd >nul 2>&1
if errorlevel 1 (
    echo Node.js bulunamadi, WinGet ile Node.js LTS kuruluyor...
    winget install --id OpenJS.NodeJS.LTS -e --accept-source-agreements --accept-package-agreements
    if exist "C:\Program Files\nodejs\npm.cmd" (
        set "PATH=C:\Program Files\nodejs;%PATH%"
    )
) else (
    echo Node.js hazir.
)

:: 3. FFmpeg kontrolu
echo.
echo [3/5] FFmpeg kontrol ediliyor...
where ffmpeg >nul 2>&1
if errorlevel 1 (
    echo FFmpeg bulunamadi, WinGet ile kuruluyor...
    winget install --id Gyan.FFmpeg -e --accept-source-agreements --accept-package-agreements
) else (
    echo FFmpeg hazir.
)

:: 4. Python sanal ortami ve paketler
echo.
echo [4/5] Python sanal ortami ve kütüphaneler kuruluyor...
if not exist ".venv\Scripts\python.exe" (
    "%PY_CMD%" -m venv .venv
)
".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install -r requirements.txt

:: 5. Remotion ve Masaustu Kisayolu
echo.
echo [5/5] Remotion hareketli grafik motoru kuruluyor...
pushd remotion
call npm.cmd install
popd

if not exist "web\frontend\dist\index.html" (
    echo Web arayuzu derleniyor...
    pushd web\frontend
    call npm.cmd install
    call npm.cmd run build
    popd
) else (
    echo Web arayuzu hazir.
)

echo.
echo Masaustune kisayol olusturuluyor...
powershell -NoProfile -Command "$ws = New-Object -ComObject WScript.Shell; $s = $ws.CreateShortcut([Environment]::GetFolderPath('Desktop') + '\Okul Reels Studyosu.lnk'); $s.TargetPath = '%~dp0baslat.bat'; $s.WorkingDirectory = '%~dp0'; $s.Save()" >nul 2>&1

echo.
echo ============================================================
echo   KURULUM BASARIYLA TAMAMLANDI!
echo   Masaustundeki "Okul Reels Studyosu" kisayolundan veya
echo   "baslat.bat" dosyasindan programi acabilirsiniz.
echo ============================================================
pause
