$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

Write-Host "[1/3] Eski derleme klasorleri temizleniyor..."
Remove-Item -Recurse -Force -ErrorAction SilentlyContinue build_pyi, dist_exe

Write-Host "[2/3] PyInstaller ile OkulReelsStudyosu.exe derleniyor..."
& ".venv\Scripts\python.exe" -m PyInstaller `
    --noconfirm `
    --onedir `
    --noconsole `
    --name "OkulReelsStudyosu" `
    --icon "marka\app.ico" `
    --distpath "dist_exe" `
    --workpath "build_pyi" `
    --add-data "web\frontend\dist;web\frontend\dist" `
    --hidden-import "uvicorn.logging" `
    --hidden-import "uvicorn.loops" `
    --hidden-import "uvicorn.loops.auto" `
    --hidden-import "uvicorn.protocols" `
    --hidden-import "uvicorn.protocols.http" `
    --hidden-import "uvicorn.protocols.http.auto" `
    --hidden-import "uvicorn.lifespan" `
    --hidden-import "uvicorn.lifespan.on" `
    --hidden-import "multipart" `
    --hidden-import "motor.worker" `
    --hidden-import "uret" `
    --hidden-import "webview" `
    --collect-all "webview" `
    --collect-all "pythonnet" `
    --collect-all "clr_loader" `
    --collect-all "librosa" `
    --collect-all "soundfile" `
    --collect-all "mediapipe" `
    --collect-data "cv2" `
    "desktop_app.py"

if ($LASTEXITCODE -ne 0) { throw "PyInstaller basarisiz oldu!" }

Write-Host "[3/3] FFmpeg, marka, muzikler ve sablonlar pakete ekleniyor..."
$appDir = Join-Path $root "dist_exe\OkulReelsStudyosu"
$binDir = Join-Path $appDir "bin"
New-Item -ItemType Directory -Force -Path $binDir | Out-Null

$ff = Get-ChildItem "$env:LOCALAPPDATA\Microsoft\WinGet\Packages\Gyan.FFmpeg*" -Recurse -Filter "ffmpeg.exe" -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty FullName
$fp = Get-ChildItem "$env:LOCALAPPDATA\Microsoft\WinGet\Packages\Gyan.FFmpeg*" -Recurse -Filter "ffprobe.exe" -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty FullName
if (-not $ff) { $ff = (Get-Command ffmpeg).Source }
if (-not $fp) { $fp = (Get-Command ffprobe).Source }
Copy-Item $ff (Join-Path $binDir "ffmpeg.exe")
Copy-Item $fp (Join-Path $binDir "ffprobe.exe")

Copy-Item (Join-Path $root "marka") (Join-Path $appDir "marka") -Recurse
Copy-Item (Join-Path $root "muzikler") (Join-Path $appDir "muzikler") -Recurse
if (Test-Path (Join-Path $root "version.json")) {
    Copy-Item (Join-Path $root "version.json") (Join-Path $appDir "version.json")
}

New-Item -ItemType Directory -Force -Path (Join-Path $appDir "remotion") | Out-Null
foreach ($rf in @("package.json", "tsconfig.json", "remotion.config.ts")) {
    Copy-Item (Join-Path $root "remotion\$rf") (Join-Path $appDir "remotion\$rf")
}
Copy-Item (Join-Path $root "remotion\src") (Join-Path $appDir "remotion\src") -Recurse
Copy-Item (Join-Path $root "remotion\public") (Join-Path $appDir "remotion\public") -Recurse
Remove-Item -Force -ErrorAction SilentlyContinue (Join-Path $appDir "remotion\public\logo.png")

New-Item -ItemType Directory -Force -Path (Join-Path $appDir "girdi") | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $appDir "cikti") | Out-Null
"" | Set-Content -Path (Join-Path $appDir "girdi\.gitkeep")
"" | Set-Content -Path (Join-Path $appDir "cikti\.gitkeep")

Write-Host "EXE PAKETI HAZIR: $appDir"
