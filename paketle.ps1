$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

$stage = Join-Path $env:TEMP ("okul_reels_paket_" + [guid]::NewGuid().ToString("N").Substring(0, 8))
$pkgRoot = Join-Path $stage "Okul_Reels_Studyosu"
New-Item -ItemType Directory -Force -Path $pkgRoot | Out-Null

$outZip = Join-Path $root "Okul_Reels_Studyosu_Tasinabilir.zip"
if (Test-Path $outZip) { Remove-Item -Force $outZip }

Write-Host "Tasima paketi hazirlaniyor..."

# Copy core files
$rootFiles = @(
    "baslat.bat",
    "agda_baslat.bat",
    "kurulum.bat",
    "requirements.txt",
    "uret.py",
    "README.md"
)
foreach ($f in $rootFiles) {
    $src = Join-Path $root $f
    if (Test-Path $src) { Copy-Item $src (Join-Path $pkgRoot $f) }
}

# Write friendly setup guide inside the portable package
@"
OKUL REELS STUDYOSU - TASINABILIR PAKET
=======================================

1. Bu ZIP dosyasini yeni bilgisayarda bir klasore cikarin (or. C:\Okul_Reels_Studyosu).
2. Ilk seferde "kurulum.bat" dosyasina cift tiklayin.
   - Python, Node.js, FFmpeg ve gerekli tum paketler otomatik kurulur.
   - Masaustune "Okul Reels Studyosu" kisayolu eklenir.
3. Kurulum bitince her zaman masaustundeki kisayoldan veya "baslat.bat" dosyasindan acabilirsiniz.
4. Ayni Wi-Fi agindaki diger ogretmenlerle paylasmak icin "agda_baslat.bat" dosyasini kullanin.
"@ | Set-Content -Path (Join-Path $pkgRoot "BENI_OKU.txt") -Encoding UTF8

# Copy folders selectively
Copy-Item (Join-Path $root "motor") (Join-Path $pkgRoot "motor") -Recurse
Get-ChildItem (Join-Path $pkgRoot "motor") -Recurse -Directory -Filter "__pycache__" | Remove-Item -Recurse -Force

Copy-Item (Join-Path $root "marka") (Join-Path $pkgRoot "marka") -Recurse
Copy-Item (Join-Path $root "muzikler") (Join-Path $pkgRoot "muzikler") -Recurse
if (Test-Path (Join-Path $root ".agents")) {
    Copy-Item (Join-Path $root ".agents") (Join-Path $pkgRoot ".agents") -Recurse
}

# Web backend + pre-built frontend dist
New-Item -ItemType Directory -Force -Path (Join-Path $pkgRoot "web\backend") | Out-Null
Copy-Item (Join-Path $root "web\backend\__init__.py") (Join-Path $pkgRoot "web\backend\__init__.py")
Copy-Item (Join-Path $root "web\backend\app.py") (Join-Path $pkgRoot "web\backend\app.py")

New-Item -ItemType Directory -Force -Path (Join-Path $pkgRoot "web\frontend") | Out-Null
Copy-Item (Join-Path $root "web\frontend\dist") (Join-Path $pkgRoot "web\frontend\dist") -Recurse
Copy-Item (Join-Path $root "web\frontend\package.json") (Join-Path $pkgRoot "web\frontend\package.json")

# Remotion without node_modules
New-Item -ItemType Directory -Force -Path (Join-Path $pkgRoot "remotion") | Out-Null
foreach ($rf in @("package.json", "tsconfig.json", "remotion.config.ts")) {
    Copy-Item (Join-Path $root "remotion\$rf") (Join-Path $pkgRoot "remotion\$rf")
}
Copy-Item (Join-Path $root "remotion\src") (Join-Path $pkgRoot "remotion\src") -Recurse
Copy-Item (Join-Path $root "remotion\public") (Join-Path $pkgRoot "remotion\public") -Recurse
Remove-Item -Force -ErrorAction SilentlyContinue (Join-Path $pkgRoot "remotion\public\logo.png")

# Empty girdi and cikti folders
New-Item -ItemType Directory -Force -Path (Join-Path $pkgRoot "girdi") | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $pkgRoot "cikti") | Out-Null
"" | Set-Content -Path (Join-Path $pkgRoot "girdi\.gitkeep")
"" | Set-Content -Path (Join-Path $pkgRoot "cikti\.gitkeep")

Write-Host "ZIP arsivi olusturuluyor..."
Compress-Archive -Path $pkgRoot -DestinationPath $outZip -CompressionLevel Optimal
Remove-Item -Recurse -Force $stage

$sizeMB = [math]::Round((Get-Item $outZip).Length / 1MB, 2)
Write-Host "TAMAMLANDI: $outZip ($sizeMB MB)"
