[Setup]
AppId={{8F4B2A9E-7C1D-4E53-9A2B-1D8E4C7A9012}
AppName=Okul Reels Stüdyosu
AppVersion=1.0.1
AppPublisher=Bahri Alp Ortaokulu
DefaultDirName={localappdata}\OkulReelsStudyosu
DefaultGroupName=Okul Reels Stüdyosu
PrivilegesRequired=lowest
AllowNoIcons=yes
OutputDir=.
OutputBaseFilename=OkulReels_Kurulum
SetupIconFile=marka\app.ico
UninstallDisplayIcon={app}\OkulReelsStudyosu.exe
Compression=lzma2/fast
SolidCompression=no
WizardStyle=modern

[Languages]
Name: "turkish"; MessagesFile: "compiler:Languages\Turkish.isl"

[Tasks]
Name: "desktopicon"; Description: "Masaüstüne kısayol oluştur"; GroupDescription: "Ek Kısayollar:"

[Files]
Source: "dist_exe\OkulReelsStudyosu\*"; DestDir: "{app}"; Excludes: "marka\ayarlar.json,marka\logo.png,marka\sablonlar.json"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "dist_exe\OkulReelsStudyosu\marka\ayarlar.json"; DestDir: "{app}\marka"; Flags: onlyifdoesntexist
Source: "dist_exe\OkulReelsStudyosu\marka\logo.png"; DestDir: "{app}\marka"; Flags: onlyifdoesntexist

[Icons]
Name: "{group}\Okul Reels Stüdyosu"; Filename: "{app}\OkulReelsStudyosu.exe"; IconFilename: "{app}\marka\app.ico"
Name: "{group}\Okul Reels Stüdyosu (Ağ Paylaşımı)"; Filename: "{app}\OkulReelsStudyosu.exe"; Parameters: "--ag"; IconFilename: "{app}\marka\app.ico"
Name: "{group}\Kaldır"; Filename: "{uninstallexe}"
Name: "{autodesktop}\Okul Reels Stüdyosu"; Filename: "{app}\OkulReelsStudyosu.exe"; IconFilename: "{app}\marka\app.ico"; Tasks: desktopicon

[Run]
Filename: "{app}\OkulReelsStudyosu.exe"; Description: "Okul Reels Stüdyosu'nu şimdi başlat"; Flags: nowait postinstall skipifsilent

