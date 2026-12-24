#define DistRoot GetEnv("BILJART_BUILD_DIST")
#if DistRoot == ""
  #define DistRoot "dist"
#endif
#ifdef TestBuild
  #define StorageRoot GetEnv("BILJART_STORAGE_ROOT")
#else
  #define StorageRoot "C:\BiljartClub"
#endif

[Setup]
#ifdef StandaloneClub
  #ifdef TestBuild
AppId={{E6D75C03-1DF2-4A84-B7C4-5C62EEA8DE71}
  #else
AppId={{C7E17F63-BBE0-43BE-9D8F-7CE39747AA21}
  #endif
AppName=Biljartclub-app
DefaultDirName={autopf}\BiljartclubZelfstandig
DefaultGroupName=Biljartclub-app
OutputBaseFilename=BiljartClubAppSetup
#else
  #ifdef StandaloneTournament
    #ifdef TestBuild
AppId={{CB088D99-15D3-4DF9-8E52-687B08AFC622}
    #else
AppId={{87E7FDF9-3028-4DD1-ACD4-CF9E6BAF66B1}
    #endif
AppName=Biljart toernooi-app
DefaultDirName={autopf}\BiljartToernooiZelfstandig
DefaultGroupName=Biljart toernooi-app
OutputBaseFilename=BiljartToernooiAppSetup
  #else
#ifdef TestBuild
AppId={{A3AC067D-9962-445A-97D7-11D6F4CA16CA}
#else
AppId={{C22D4C0B-4930-4623-AE26-9D2053E4F91A}
#endif
AppName=Biljart Club en Toernooi
DefaultDirName={autopf}\BiljartApps
DefaultGroupName=Biljart Apps
OutputBaseFilename=BiljartAppsSetup
  #endif
#endif
AppVersion=1.4
OutputDir=installer
Compression=lzma
SolidCompression=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
#ifdef TestBuild
PrivilegesRequired=lowest
Uninstallable=no
#else
PrivilegesRequired=admin
#endif

[Languages]
Name: "dutch"; MessagesFile: "compiler:Languages\Dutch.isl"

[Types]
#ifdef StandaloneClub
Name: "full"; Description: "Biljartclub-app installeren"
#else
#ifdef StandaloneTournament
Name: "full"; Description: "Toernooi-app installeren"
#else
Name: "both"; Description: "Beide apps installeren"
Name: "club"; Description: "Alleen de club-app installeren"
Name: "tournament"; Description: "Alleen de toernooi-app installeren"
#endif
#endif

[Components]
#ifdef StandaloneClub
Name: "club"; Description: "Biljartclub-app"; Types: full; Flags: fixed
#else
#ifdef StandaloneTournament
Name: "tournament"; Description: "Toernooi-app"; Types: full; Flags: fixed
#else
Name: "club"; Description: "Biljartclub-app"; Types: both club
Name: "tournament"; Description: "Toernooi-app"; Types: both tournament
#endif
#endif

[Files]
#ifndef StandaloneTournament
Source: "{#DistRoot}\BiljartClubApp\*"; DestDir: "{app}\ClubApp"; Components: club; Excludes: "instance\*,*.db,coordinator.password,session.secret"; Flags: ignoreversion recursesubdirs createallsubdirs
#endif
#ifndef StandaloneClub
Source: "{#DistRoot}\BiljartToernooiApp\*"; DestDir: "{app}\ToernooiApp"; Components: tournament; Excludes: "instance\*,*.db,coordinator.password,session.secret"; Flags: ignoreversion recursesubdirs createallsubdirs
#endif

[Dirs]
#ifndef StandaloneTournament
Name: "{app}\ClubApp\instance"; Components: club; Permissions: users-modify; Flags: uninsneveruninstall
#endif
#ifndef StandaloneClub
Name: "{app}\ToernooiApp\instance"; Components: tournament; Permissions: users-modify; Flags: uninsneveruninstall
#endif
Name: "{#StorageRoot}"; Permissions: users-modify; Flags: uninsneveruninstall
#ifndef StandaloneTournament
Name: "{#StorageRoot}\ClubApp\Backups"; Components: club; Flags: uninsneveruninstall
Name: "{#StorageRoot}\ClubApp\Rapporten"; Components: club; Flags: uninsneveruninstall
#endif
#ifndef StandaloneClub
Name: "{#StorageRoot}\ToernooiApp\Backups"; Components: tournament; Flags: uninsneveruninstall
Name: "{#StorageRoot}\ToernooiApp\Rapporten"; Components: tournament; Flags: uninsneveruninstall
#endif

#ifndef TestBuild
[Icons]
#ifndef StandaloneTournament
Name: "{group}\Biljartclub-app"; Filename: "{app}\ClubApp\BiljartClubApp.exe"; Components: club
Name: "{commondesktop}\Biljartclub-app"; Filename: "{app}\ClubApp\BiljartClubApp.exe"; Components: club
#endif
#ifndef StandaloneClub
Name: "{group}\Toernooi-app"; Filename: "{app}\ToernooiApp\BiljartToernooiApp.exe"; Components: tournament
Name: "{commondesktop}\Toernooi-app"; Filename: "{app}\ToernooiApp\BiljartToernooiApp.exe"; Components: tournament
#endif

[Run]
#ifndef StandaloneTournament
Filename: "powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -File ""{app}\ClubApp\setup_windows.ps1"" -AppName ""BiljartClubApp"" -Installed"; Description: "Wachtwoord club-app tonen"; Components: club; Flags: waituntilterminated postinstall skipifsilent runasoriginaluser
Filename: "netsh.exe"; Parameters: "advfirewall firewall add rule name=""BiljartClubApp TCP 5000"" dir=in action=allow protocol=TCP localport=5000 profile=Private program=""{app}\ClubApp\BiljartClubApp.exe"""; Components: club; Flags: runhidden waituntilterminated postinstall skipifsilent
Filename: "{app}\ClubApp\BiljartClubApp.exe"; Description: "Start de club-app"; Components: club; Flags: nowait postinstall skipifsilent runasoriginaluser
#endif
#ifndef StandaloneClub
Filename: "powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -File ""{app}\ToernooiApp\setup_windows.ps1"" -AppName ""BiljartToernooiApp"" -Installed"; Description: "Wachtwoord toernooi-app tonen"; Components: tournament; Flags: waituntilterminated postinstall skipifsilent runasoriginaluser
Filename: "netsh.exe"; Parameters: "advfirewall firewall add rule name=""BiljartToernooiApp TCP 5001"" dir=in action=allow protocol=TCP localport=5001 profile=Private program=""{app}\ToernooiApp\BiljartToernooiApp.exe"""; Components: tournament; Flags: runhidden waituntilterminated postinstall skipifsilent
Filename: "{app}\ToernooiApp\BiljartToernooiApp.exe"; Description: "Start de toernooi-app"; Components: tournament; Flags: nowait postinstall skipifsilent runasoriginaluser
#endif

[UninstallRun]
#ifndef StandaloneTournament
Filename: "netsh.exe"; Parameters: "advfirewall firewall delete rule name=""BiljartClubApp TCP 5000"" program=""{app}\ClubApp\BiljartClubApp.exe"""; RunOnceId: "ClubFirewall"; Components: club; Flags: runhidden waituntilterminated
#endif
#ifndef StandaloneClub
Filename: "netsh.exe"; Parameters: "advfirewall firewall delete rule name=""BiljartToernooiApp TCP 5001"" program=""{app}\ToernooiApp\BiljartToernooiApp.exe"""; RunOnceId: "TournamentFirewall"; Components: tournament; Flags: runhidden waituntilterminated
#endif
#endif

[Code]
procedure PrepareAppData(const Subfolder, AppName: String);
var
  ResultCode: Integer;
  Parameters: String;
begin
  Parameters := '-NoProfile -ExecutionPolicy Bypass -File "' +
    ExpandConstant('{app}\') + Subfolder + '\setup_windows.ps1' +
    '" -AppName "' + AppName + '" -MigrationOnly -Installed';
#ifdef TestBuild
  if not Exec(ExpandConstant('{sys}\WindowsPowerShell\v1.0\powershell.exe'),
#else
  if not ExecAsOriginalUser(ExpandConstant('{sys}\WindowsPowerShell\v1.0\powershell.exe'),
#endif
    Parameters, '', SW_HIDE, ewWaitUntilTerminated, ResultCode) then
    RaiseException('Het voorbereiden van de gegevens kon niet worden gestart.');
  if ResultCode <> 0 then
    RaiseException('Het voorbereiden van de gegevens is mislukt (code ' +
      IntToStr(ResultCode) + '). De oude bestanden zijn niet verwijderd.');
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssPostInstall then
  begin
    if WizardIsComponentSelected('club') then
      PrepareAppData('ClubApp', 'BiljartClubApp');
    if WizardIsComponentSelected('tournament') then
      PrepareAppData('ToernooiApp', 'BiljartToernooiApp');
  end;
end;
