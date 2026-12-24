# Toernooi-app

De toernooi-app is een afzonderlijke applicatie voor de organisatie van Libre-
en Bandtoernooien. De app heeft een eigen SQLite-database, eigen instellingen en
een eigen coördinatorwachtwoord. De club-app wordt apart beschreven in
[README.md](README.md).

## Windows: installeren en starten

1. Download de
   [installer voor de toernooi-app](https://github.com/tavmunster-art/biljartclub_app/raw/refs/heads/individual-apps/installer/BiljartToernooiAppSetup.exe)
   en voer die uit.
2. Laat het coördinatorwachtwoord aan het einde van de installatie tonen en
   bewaar het. Het staat ook in `C:\BiljartClub\ToernooiApp\coordinator.password`.
3. Start de **Toernooi-app** en log in. De lokale browser opent op
   `http://127.0.0.1:5001`.

De installer vraagt Windows-beheerdersrechten. De twee apps kunnen naast elkaar
draaien. Bij de eerste start kan de toernooi-app een bestaande
toernooidatabase uit een eerdere installatie kopiëren; als die ontbreekt, kan
een oude clubdatabase als uitgangspunt dienen. Een bestaande nieuwe database
wordt niet vervangen en de oude database blijft behouden.

## Spelers overnemen

Bij uitloggen of seizoen afsluiten slaat de club-app de spelers en moyennes op
in `C:\BiljartClub\biljartspelers.csv`. Als dit bestand beschikbaar en geldig
is, vervangt de toernooi-app bij het **starten** zijn deelnemerslijst door die
lijst. Eerder verwijderde clubspelers komen dan niet terug.

Extra deelnemers kun je in **Beheer** toevoegen of met een CSV importeren.
De CSV bevat de kolommen `name` (of `naam`), `avg_libre` en `avg_band`.
Extra deelnemers die niet in de clubspelerslijst staan, moeten na een herstart
opnieuw worden toegevoegd. Bestaande toernooien en uitslagen blijven behouden.
Ontbreekt de gedeelde lijst of is deze ongeldig, dan blijft de bestaande
deelnemerslijst behouden en verschijnt een melding.

Voor gebruik op een andere computer kun je een CSV-bestand overzetten en
handmatig importeren.

## Toernooi organiseren

De app heeft twee schermen:

### Beheer

1. Zoek en selecteer minimaal 3 en maximaal 20 deelnemers.
2. Vul de naam, spelsoort en het maximumaantal beurten in.
3. Vul voor de planning de beschikbare duur, het aantal tafels en eventueel
   de beurtduur in. **Bereken aanbeveling** geeft advies; met
   **Aanbeveling gebruiken** maak je het aanbevolen toernooi aan. Bij te weinig
   beschikbare tijd voor een groepsfase kan een knock-outsysteem worden
   geadviseerd.
4. Of kies **Toernooi aanmaken** voor een groepsindeling met het zelf ingevulde
   maximumaantal beurten.

Onder **Toernooien** kies je met **Wedstrijden** een bestaand toernooi of
verwijder je het. Na aanmaken opent het wedstrijdscherm van het nieuwe
toernooi. De gemaakte keuze blijft actief bij het wisselen tussen de schermen.

### Wedstrijden

Hier staat het op **Beheer** gekozen toernooi. Registreer per partij de
caramboles en beurten en sla de uitslag op. Opgeslagen uitslagen kunnen worden
gecorrigeerd. De app toont standen en biedt waar van toepassing de volgende
ronde, finale of afsluiting aan.

Bij groepen speelt iedere speler tegen de andere spelers in de groep; bij
meerdere groepen spelen de groepswinnaars een finale. Bij knock-out gaan
winnaars door naar de volgende ronde. De uitgebreide spelregels en
puntentelling staan onder **Help** in de app.

## Backup, rapportage en uitloggen

Onder **Beheer → Backup en rapportage**:

- Maak een backup van alle toernooien en deelnemers, of herstel een eerdere
  backup. Herstellen vervangt de huidige toernooigegevens.
- Maak een tussen- of eindrapport van het gekozen toernooi en open bestaande
  PDF-rapporten. Bij afsluiten wordt ook een rapport aangemaakt.

Bij **Uitloggen** vraagt de app om bevestiging en stopt vervolgens de
toernooiserver voor alle aangesloten gebruikers. Opgeslagen toernooien en
resultaten blijven behouden.

| Gegevens | Standaardlocatie op Windows |
| --- | --- |
| Backups | `C:\BiljartClub\ToernooiApp\Backups` |
| PDF-rapporten | `C:\BiljartClub\ToernooiApp\Rapporten` |
| Wachtwoord en sessiegeheim | `C:\BiljartClub\ToernooiApp` |
| Gedeelde clubspelerslijst | `C:\BiljartClub\biljartspelers.csv` |

De database staat in de map `instance` van de geïnstalleerde toernooi-app.
Vanuit broncode is de standaardlocatie `tournament_data\instance\biljart.db`.
Op Linux en macOS is de standaard gegevensmap `~/BiljartClub`. Beveilig de
computer en bestanden; de Windows-installatie geeft lokale gebruikers
schrijfrechten op `C:\BiljartClub`.

## Vanuit broncode draaien

Benodigd: Python 3.11 of hoger en de projectbestanden van de huidige apps.
Installeer de afhankelijkheden en start vanuit de projectmap:

```powershell
python -m pip install Flask Flask-SocketIO reportlab
python run_toernooi.py
```

Voor inloggen is een coördinatorwachtwoord nodig. De Windows-setup maakt zo nodig
het wachtwoordbestand aan; bij gebruik van broncode kan ook
`COORDINATOR_PASSWORD` voor het proces worden ingesteld. Bewaar wachtwoorden niet
in de broncode.

De standaardpoort is 5001; `APP_PORT` en `APP_HOST` wijzigen poort en bindadres.
Voor afwijkende opslaglocaties zijn `BILJART_DATA_DIR`,
`BILJART_STORAGE_ROOT`, `BILJART_USER_HOME_DIR` en
`BILJART_MEMBER_SNAPSHOT_PATH` beschikbaar. Geef beide apps dezelfde
`BILJART_MEMBER_SNAPSHOT_PATH` als de gedeelde spelerslijst wordt verplaatst.

Zie [de club-README](README.md) voor het bouwen van de Windows-installers.
