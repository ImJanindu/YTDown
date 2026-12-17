; YTDown Windows Installer Script (Inno Setup 6)
; Default build produces a 100% zero-dependency installer (YTDown.exe + FFmpeg + FFprobe + Deno).
; Pass /DLiteBuild to ISCC for a lightweight installer without bundled FFmpeg/Deno.

#define MyAppName "YTDown"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "Janindu Malshan"
#define MyAppURL "https://github.com/ImJanindu/YTDown"
#define MyAppExeName "YTDown.exe"

#ifdef LiteBuild
  #define MyOutputFilename "YTDown-Setup-" + MyAppVersion + "-Lite"
#else
  #define MyOutputFilename "YTDown-Setup-" + MyAppVersion
#endif

[Setup]
AppId={{8E9B7D4C-4B21-4F62-9A5E-6D2C91E4A710}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
AllowNoIcons=yes
LicenseFile=..\LICENSE
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir=..\dist\installer
OutputBaseFilename={#MyOutputFilename}
SetupIconFile=..\desktop\assets\ytdown.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
UninstallDisplayName={#MyAppName}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
CloseApplications=yes
RestartApplications=no
DisableProgramGroupPage=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "..\dist\{#MyAppExeName}"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\LICENSE"; DestDir: "{app}"; Flags: ignoreversion
#ifndef LiteBuild
; Bundled zero-dependency runtimes (FFmpeg essentials + FFprobe + Deno JS runtime)
Source: "..\dist\bin\ffmpeg.exe"; DestDir: "{app}\bin"; Flags: ignoreversion
Source: "..\dist\bin\ffprobe.exe"; DestDir: "{app}\bin"; Flags: ignoreversion
Source: "..\dist\bin\deno.exe"; DestDir: "{app}\bin"; Flags: ignoreversion
#endif

[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\{#MyAppExeName}"; Comment: "Minimalist YouTube & YouTube Music Downloader"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\{#MyAppExeName}"; Tasks: desktopicon; Comment: "Minimalist YouTube & YouTube Music Downloader"

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent
