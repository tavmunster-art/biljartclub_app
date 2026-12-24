# Biljartclub-app

De biljartclub-app ondersteunt een clubcompetitie Libre en Band: van het
selecteren van spelers en maken van wedstrijden tot het tellen, bevestigen en
bekijken van resultaten. De app draait op een computer in het lokale netwerk;
tellers kunnen via hun telefoon, tablet of laptop meedoen.

De afzonderlijke toernooi-app heeft een eigen database en wordt beschreven in
[README_TOERNOOI.md](README_TOERNOOI.md).

## Windows: installeren en starten

1. Download de
   [installer voor de club-app](https://github.com/tavmunster-art/biljartclub_app/raw/refs/heads/individual-apps/installer/BiljartClubAppSetup.exe)
   en voer die uit.
2. Laat het coördinatorwachtwoord aan het einde van de installatie tonen en
   bewaar het. Het staat ook in `C:\BiljartClub\ClubApp\coordinator.password`.
3. Start de **Biljartclub-app** en log in. De lokale browser opent op
   `http://127.0.0.1:5000`.

De installer vraagt Windows-beheerdersrechten. De club- en toernooi-app hebben
eigen installatie- en verwijdervermeldingen en kunnen naast elkaar draaien.
Gegevens uit een eerdere installatie worden waar mogelijk gekopieerd zonder
bestaande nieuwe bestanden of de oude installatie te overschrijven.

## De club-app gebruiken

### Matching

- Kies de speeldatum en selecteer de aanwezige spelers.
- Maak automatisch wedstrijden of stel handmatig een wedstrijd tussen twee
  spelers samen. Automatische matching probeert herhaalde ontmoetingen te
  beperken en maakt per koppeling een Libre- en een Bandpartij. Spelers zonder
  tegenstander worden gemeld.
- Volg actieve wedstrijden en controleer ontvangen uitslagen. De coördinator
  kan uitslagen corrigeren en bevestigen voordat ze definitief worden opgeslagen.
- Is een uitslag op papier geteld of valt de verbinding weg, dan kan de
  coördinator deze handmatig invoeren. Ook een geclaimde wedstrijd kan na
  bevestiging worden overgenomen; de teller kan daarna geen uitslag meer
  insturen.

### Administratie

Open de gewenste uitklapbare rubriek:

- **Speler administratie**: spelers toevoegen, Libre- en Bandmoyennes wijzigen
  of spelers verwijderen. Bij verwijderen worden ook de resultaten van die
  speler verwijderd.
- **Rapportage**: een clubdagbackup en tussenrapport maken, een backup
  herstellen of het seizoen afsluiten.
- **Instellingen**: het maximumaantal beurten en het coördinatorwachtwoord
  instellen.

Een tussenrapport bevat de resultaten van het lopende seizoen. Seizoen afsluiten
maakt eerst een rapport en backup, werkt de startmoyennes bij en verwijdert daarna
de seizoensresultaten. Dit kan niet zolang er actieve of wachtende wedstrijden
zijn. Resultaten kunnen via de backup worden teruggezet.

### Overzichten

Bekijk de **ranking**, **historie** en het **dashboard** met grafieken. Het
dashboard laadt Chart.js via internet; zonder verbinding kunnen de grafieken
ontbreken.

### Tellen op een ander apparaat

1. Verbind de computer en de apparaten van tellers met hetzelfde lokale
   wifi-netwerk of dezelfde hotspot.
2. Open op elk tellerapparaat `http://<server-ip>:5000/teller`. Het lokale
   serveradres staat op het scherm **Matching**. `127.0.0.1` werkt alleen op
   de computer waarop de app draait.
3. Kies en claim een beschikbare wedstrijd, tel de caramboles en stuur het
   resultaat naar de coördinator ter bevestiging.

Gebruik een vertrouwd netwerk; op een gastnetwerk kan apparaat-isolatie de
verbinding blokkeren.

## Uitloggen en gegevens

Bij **Uitloggen** worden de actuele spelers en moyennes opgeslagen in
`C:\BiljartClub\biljartspelers.csv` en stopt de clubserver voor alle tellers.
Het vorige CSV-bestand wordt vervangen en actieve wedstrijden verdwijnen.
Mislukt het opslaan, dan blijven de sessie en de server actief.

De toernooi-app leest deze gedeelde lijst bij het starten. Zie
[de toernooi-handleiding](README_TOERNOOI.md) voor de gevolgen voor bestaande
toernooideelnemers.

Standaard bewaart de club-app op Windows:

| Gegevens | Locatie |
| --- | --- |
| Backups | `C:\BiljartClub\ClubApp\Backups` |
| PDF-rapporten | `C:\BiljartClub\ClubApp\Rapporten` |
| Wachtwoord en sessiegeheim | `C:\BiljartClub\ClubApp` |
| Gedeelde spelerslijst | `C:\BiljartClub\biljartspelers.csv` |

De SQLite-database staat in de map `instance` van de geïnstalleerde club-app.
Bij gebruik vanuit broncode is dat `instance\biljart.db` in de projectmap.
Op Linux en macOS is de standaard gegevensmap `~/BiljartClub`.
Beveilig de computer en deze bestanden: het wachtwoord en de spelersgegevens
zijn lokaal opgeslagen en de Windows-installatie geeft lokale gebruikers
schrijfrechten op `C:\BiljartClub`.

## Vanuit broncode draaien

Benodigd: Python 3.11 of hoger en de projectbestanden van de huidige apps.
Installeer de afhankelijkheden en start vanuit de projectmap:

```powershell
python -m pip install Flask Flask-SocketIO reportlab
python run_club.py
```

Voor inloggen moet een coördinatorwachtwoord beschikbaar zijn. De Windows-setup
maakt zo nodig het wachtwoordbestand aan; bij gebruik van broncode kan ook de
omgevingsvariabele `COORDINATOR_PASSWORD` voor het proces worden ingesteld.
Bewaar wachtwoorden niet in de broncode.

De standaard luisterpoort is 5000. `APP_PORT` en `APP_HOST` wijzigen poort en
bindadres; standaard luistert de server op `0.0.0.0`. Voor afwijkende
opslaglocaties zijn `BILJART_DATA_DIR`, `BILJART_STORAGE_ROOT`,
`BILJART_USER_HOME_DIR` en `BILJART_MEMBER_SNAPSHOT_PATH` beschikbaar.

### Windows-installers bouwen

Installeer PyInstaller en Inno Setup 6 en voer `build_windows.bat` uit vanuit de
projectmap. Dit maakt `installer\BiljartClubAppSetup.exe` en
`installer\BiljartToernooiAppSetup.exe`. Het script overschrijft deze bestanden
niet: verplaats een bestaande installer voordat je opnieuw bouwt. Tijdelijke
buildbestanden komen in een nieuwe map onder `%TEMP%`.

## Hulp

Gebruik **Help** in de app voor de uitgebreide gebruiksaanwijzing. Meld
problemen via een issue in de GitHub-repository.
