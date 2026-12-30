# RailDeck

Een bedieningspaneel voor Train Sim World 7 op Windows. Je kunt rijden met een Stream Deck XL, een TSC-X, beide apparaten samen of een muis in de offline demo. De knoppen zijn Nederlandstalig.

**English** · Download the repository as a ZIP and extract it. Install 64-bit Python 3.12 for Windows, then double-click `Start.cmd`. The app opens in offline practice mode. Click **Treinen** to pick a train or **Auto TSW** for live use. The TSC-X needs one-time calibration. All controls are labelled in Dutch. [Train list](TRAINS.md) · [Hardware setup](#tsc-x)

![Virtueel Stream Deck en TSC-X met een oefenrit in de Koploper](preview.png)

## Beginnen

1. Installeer [Python voor Windows](https://www.python.org/downloads/windows/) met de Python Launcher en Tcl/Tk. Getest met Python 3.12 x64.
2. Kies op GitHub **Code → Download ZIP** en pak het bestand uit. Open de uitgepakte map en dubbelklik op **Start.cmd**. Bij de eerste start installeert het script de pakketten uit `requirements.txt` in een aparte map `.venv`. Hiervoor is internet nodig.
3. De Koploper staat rijklaar in de demo. Schuif **Tractie** rechts omhoog. Bekijk de snelheid op toets twee en zet de tractie met **Nul** terug. Sleep **Treinrem** omhoog, wacht tot je stilstaat en druk **Rem los**.
4. Via **Treinen → land → trein** begin je een nieuwe oefenrit. Met **Menu** of **Esc** ga je terug. Minimaliseren houdt de fysieke bediening actief. Sluit het venster om het deck vrij te geven.

De app ondersteunt één actieve sessie. De opdrachten `Start.cmd --demo` en `Start.cmd --auto` kiezen een modus. Met `Start.cmd --screen` start je zonder USB of joystick. Sluit een lopende sessie eerst af om de hardwarekeuze te wijzigen.

## 46 profielen en 77 cabineklassen

![Treinkiezer met Duitse treinprofielen](fleet.png)

De [treinlijst](TRAINS.md) vermeldt alle profielen, gegroepeerde varianten, hendels en lichtbediening. De catalogus is ingebouwd. Je kunt alle profielen oefenen zonder de betreffende DLC te bezitten. In TSW heb je de betreffende content nodig. De app bevat geen treinen of spelbestanden.

- **Rijden** groepeert richting, deuren, verlichting en tyfoon. De onderste rij blijft op de bedieningspagina’s beschikbaar voor tractie, rem, bevestiging en noodrem.
- **Licht** bevat extra schakelaars per cabine. Op de SNG kun je bijvoorbeeld de treinverlichting en leeslamp bedienen. Op de Koploper zijn ook de afzonderlijke seinlampen beschikbaar.
- **Beveiliging** groepeert functies voor onder meer ATB, PZB en AWS. Bij de ICM schakelt **ATB aan** de zekering in. Controleer in de cabine of ATB ook actief wordt. Op andere profielen kan een veiligheidstoets een schakelaar omzetten.
- **Standen** biedt snelle keuzes voor directe hendels. **Meters** toont onder meer snelheid, luchtdruk en de volgende beperking als de gegevens beschikbaar zijn.

De demo gebruikt een fictieve lijn met snelheidswisselingen. De versnelling en remvertraging verschillen per voertuiggroep. De beveiliging is een vereenvoudigd oefenmodel. Camera- en HUD-toetsen tonen alleen feedback. Gebruik **Opnieuw** voor een verse rit.

## Auto TSW

Kies **Auto TSW**. Met **Start TSW** op het hoofdmenu start de Steam-versie met `-HTTPAPI`. Wie het spel apart opent, voegt `-HTTPAPI` toe bij de Steam-startopties van TSW 7. Start het spel opnieuw als deze optie net is toegevoegd. Ga op de bestuurdersstoel zitten en laat TSW op de voorgrond staan.

RailDeck volgt de klasse, het voertuignummer en waar beschikbaar de actieve cabine via het lokale adres `127.0.0.1:31270`. Het leest de door het spel aangemaakte CommAPIKey lokaal. Deel de sleutel nooit. Auto wisselt de bediening bij een ander voertuig. Bij een onbekend type verschijnt de basisbediening. De virtuele hendels dienen in Auto als uitlezing. Bedienen doe je dan via de fysieke apparaten.

De Koploper heeft een eigen koppeling. Bij de overige profielen gebruikt RailDeck directe hendels en extra verlichting zodra de API de benodigde namen, schrijfbaarheid en waarden bevestigt. Per hendel is er een terugval op TSW-toetsen. **Via toets** betekent dat de bediening relatief werkt. De fysieke stand en de stand in het spel kunnen dan verschillen. Een gecombineerde hendel gebruikt dezelfde as voor tractie en remmen. Bij ontbrekende data kunnen meters leeg blijven.

De toetsbediening gaat uit van de standaardindeling. Controleer de remrichting bij stilstand in de TSW-toetsinstellingen. Voor aparte automatische remmen gebruikt de terugval apostrof voor meer en puntkomma voor minder rem. Pas zo nodig `relative()` in `cab.py` aan. Zie ook de [bedieningsgids van Dovetail](https://support.dovetailgames.com/hc/en-us/articles/36105734473234-Train-Sim-World-Controls-Guide).

## TSC-X

De virtuele TSC-X heeft drie hendels en elf knoppen. Probeer de twee virtuele panelen samen in de demo. De app leest een fysieke joystick via Windows WinMM en heeft geen Stream Deck nodig om te rijden.

1. Sluit de controller aan en open **Kalibreer**. Selecteer zo nodig de juiste joystick. Controleer of de meters op de hendels reageren.
2. Wijs de assen toe. Leg de ruststand en uiterste stand per hendel vast. Leer de gewenste knoppen door ze in te drukken. Schakel de fysieke bediening in en sla op.
3. Probeer eerst de demo. Na aansluiten en bij een treinwissel neemt RailDeck de eerste asstanden als uitgangspunt. Breng een absolute hendel eerst naar de stand die je op het scherm ziet. Beweeg hem daarna om over te nemen.
4. Schakel dubbele toewijzingen in andere controllerprogramma’s uit. Laat één toepassing per hendel de opdrachten naar het spel sturen.

De toewijzing is lokaal en gedeeld. RailDeck vertaalt die naar de gekozen trein. De derde as bedient in de demo de locrem. In Auto gebeurt dat met relatieve toetsen en is het effect afhankelijk van de loc. Documentatie van de fabrikant staat bij [Sim Workshop](https://www.simworkshop.net/products/tsc-x-train-simulator-controller).

## Stream Deck XL

De fysieke koppeling is bedoeld voor de XL met 32 toetsen en USB-ID `0fd9:008f`. Sluit andere programma’s die hetzelfde deck bedienen. RailDeck probeert na loskoppelen opnieuw verbinding te maken. Zonder XL blijven het venster en een ingeschakelde TSC-X beschikbaar. In **Deck** kun je de helderheid wijzigen. Houd **Deck uit** twee seconden ingedrukt om af te sluiten.

## Controle en ontwikkeling

De offline tests gebruiken gesimuleerde TSW-antwoorden en joystickrapporten. Ze controleren onder meer de profielkeuze, verwisseling van cabines, directe standen, focusverlies en het loskoppelen. De profielen zijn nog niet allemaal live gereden. Fysieke TSC-X-kalibratie en de werking van individuele cabinefuncties moeten op de eigen installatie worden geverifieerd.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -v
.\.venv\Scripts\python.exe app.py --demo
```

| Bestand | Functie |
|---|---|
| `profiles.py`, `inventory.json` | Profielnamen en exacte cabineklassen |
| `cab.py`, `layout.py`, `keyart.py` | Knopindeling, Koploper en afbeeldingen |
| `handles.py`, `lamps.py`, `discover.py` | Hendelstanden, lichtschakelaars en API-detectie |
| `simulator.py`, `controller.py`, `windows_io.py` | Aanmelding bij TSW, terugkoppeling en invoer |
| `desk.py`, `demo.py` | Gedeelde bediening en offline oefenrit |
| `tscx.py`, `calibration.py`, `device.py` | Fysieke controllers |
| `app.py`, `virtual.py` | Windows-venster en virtuele hendels |

Instellingen en het lokale logboek staan in `%LOCALAPPDATA%\RailDeck`. Bij een probleem zijn treintype, route, cabinezijde, bedieningsmodus en het resultaat van de toets nuttig. Laat sleutels, gebruikersnamen, saves en spelbestanden weg.

Onafhankelijk hobbyproject voor simulatie. Niet verbonden aan Dovetail Games, Elgato of Sim Workshop.
