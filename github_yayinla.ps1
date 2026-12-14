param(
    [Parameter(Mandatory=$true)]
    [string]$Version
)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

$cleanVer = $Version.TrimStart('v','V')
Write-Host "=== Yeni Surum Hazirlaniyor: v$cleanVer ==="

# 1. version.json guncelle
$verObj = Get-Content "version.json" -Raw -Encoding UTF8 | ConvertFrom-Json
$verObj.version = $cleanVer
[System.IO.File]::WriteAllText((Join-Path $root "version.json"), ($verObj | ConvertTo-Json -Depth 4), [System.Text.UTF8Encoding]::new($false))

# 2. installer.iss AppVersion guncelle
$iss = Get-Content "installer.iss" -Raw -Encoding UTF8
$iss = $iss -replace 'AppVersion=.*', "AppVersion=$cleanVer"
Set-Content "installer.iss" $iss -Encoding UTF8

# 3. Frontend + EXE + Kurulum derle
Push-Location "web\frontend"
& npm.cmd run build
if ($LASTEXITCODE -ne 0) { throw "Frontend build hatasi!" }
Pop-Location

& powershell -NoProfile -ExecutionPolicy Bypass -File "$root\build_exe.ps1"
$iscc = Get-ChildItem "$env:LOCALAPPDATA\Programs\Inno Setup*", "C:\Program Files*\Inno Setup*" -Filter "ISCC.exe" -Recurse -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty FullName
& $iscc "$root\installer.iss"
if ($LASTEXITCODE -ne 0) { throw "Inno Setup hatasi!" }

# 4. Git commit & tag
if (-not (Test-Path ".git")) {
    git init
}
git add .
git commit -m "Release v$cleanVer"
git tag -f "v$cleanVer"

Write-Host ""
Write-Host "=== OkulReels_Kurulum.exe (v$cleanVer) HAZIR! ==="
if (Get-Command gh -ErrorAction SilentlyContinue) {
    Write-Host "GitHub Release yukleniyor..."
    git push origin main --tags
    gh release create "v$cleanVer" "OkulReels_Kurulum.exe" --title "Okul Reels Studyosu v$cleanVer" --notes "Otomatik guncelleme paketi v$cleanVer"
} else {
    Write-Host "Simdi su adimlari yapin:"
    Write-Host "  1. git push origin main --tags"
    Write-Host "  2. GitHub deponuzda Releases -> Draft a new release -> Tag: v$cleanVer secip OkulReels_Kurulum.exe dosyasini yukleyin."
}
