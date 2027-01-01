# RailDeck

Ontwikkeld en onderhouden door **Sebastiaan Tol** ([smokkelaar](https://github.com/smokkelaar)).

Copyright (C) 2026-2027 Sebastiaan Tol. RailDeck is vrije software onder de [GNU General Public License, uitsluitend versie 3](../LICENSE) (GPL-3.0-only), zonder garantie. Commercieel gebruik en doorverkoop zijn toegestaan. Wie aangepaste versies verspreidt, moet ze onder GPLv3 houden en de bijbehorende broncode volgens de licentie beschikbaar stellen. Onderdelen van derden behouden hun eigen licenties. [Broncode en installers](https://github.com/smokkelaar/RailDeck/releases).

Een bedieningspaneel voor Train Sim World 7 op Windows. Je kunt rijden met een Stream Deck XL, een TSC-X, beide apparaten samen of een muis in de offline demo.

[**Download voor Windows x64**](https://github.com/smokkelaar/RailDeck/releases/latest) · [English overview](../README.md) · [Engelse snelstartgids](QUICKSTART.md) · [Treinlijst](TRAINS.md) · [Proeven in TSW](TESTING.md)

> **Vragen over RailDeck?** Ga naar [Server of Smokkelaar](https://discord.gg/XTkCwmTa97) en kies `#tsw7`. Nederlands en Engels zijn allebei welkom.

![Virtueel Stream Deck en TSC-X met een oefenrit in de Koploper](assets/preview.png)

## Beginnen

1. Sluit een eventueel geopende versie van RailDeck. Download de installer hierboven en kies de taal. Bij een update kun je over de vorige installatie heen installeren. Het bestand is niet digitaal ondertekend. De release bevat een SHA-256-controlebestand.
2. De installer plaatst de app voor de huidige gebruiker in `%LOCALAPPDATA%\Programs\RailDeck`. Gebruik **RailDeck Demo** in het startmenu om te oefenen. **RailDeck Auto** en de bureaubladsnelkoppeling volgen TSW.
3. Via **Taal** in het venster of **Menu → Deck → Taal** op de XL wissel je zonder herstart. RailDeck bewaart je voorkeur. De taal van TSW zelf blijft gelijk. Voor Chinese en Japanse tekst gebruikt RailDeck de bijbehorende Windows-lettertypen.
4. Verwijderen kan via de geïnstalleerde apps van Windows. De kalibratie en taalkeuze blijven bewaard in `%LOCALAPPDATA%\RailDeck`.

Met **Zoeken** of **Ctrl+F** vind je knoppen voor de actieve trein. Probeer bij de Koploper bijvoorbeeld **parkeerrem**, **rijrichting** of **ATB**. Kies met de pijltjestoetsen een resultaat en druk op **Enter**. RailDeck opent de pagina en markeert de knop zes seconden op het scherm en op de XL. De trein ontvangt geen opdracht. Ga voor het bedienen terug naar TSW.

### Vanuit de broncode starten

1. Installeer [Python voor Windows](https://www.python.org/downloads/windows/) met de Python Launcher en Tcl/Tk. Getest met Python 3.12 x64.
2. Kies op GitHub **Code → Download ZIP** en pak het bestand uit. Open de uitgepakte map en dubbelklik op **Start.cmd**. Bij de eerste start installeert het script de pakketten uit `requirements.txt` in een aparte map `.venv`. Hiervoor is internet nodig.
3. De Koploper staat rijklaar in de demo. Schuif **Tractie** rechts omhoog. Bekijk de snelheid op toets twee en zet de tractie met **Nul** terug. Sleep **Treinrem** omhoog, wacht tot je stilstaat en druk **Rem los**.
4. Via **Treinen → land → trein** begin je een nieuwe oefenrit. Met **Menu** of **Esc** ga je terug. Minimaliseren houdt de fysieke bediening actief. Sluit het venster om het deck vrij te geven.

De app ondersteunt één actieve sessie. De opdrachten `Start.cmd --demo` en `Start.cmd --auto` kiezen een modus. Met `Start.cmd --screen` start je zonder USB of joystick. Sluit een lopende sessie eerst af om de hardwarekeuze te wijzigen.

## 46 profielen en 77 cabineklassen

![Treinkiezer met Duitse treinprofielen](assets/fleet.png)

De [treinlijst](TRAINS.md) vermeldt alle profielen, gegroepeerde varianten, hendels en lichtbediening. De catalogus is ingebouwd. Je kunt alle profielen oefenen zonder de betreffende DLC te bezitten. In TSW heb je de betreffende content nodig. De app bevat geen treinen of spelbestanden.

- **Rijden** groepeert richting, deuren, verlichting en tyfoon. In de XL-proefversie staat **Menu** met de trein linksboven (A1). De gekleurde bovenstreep geeft aan dat je naar een ander scherm gaat. Gebruik de drie rechterkolommen voor navigatie en G4/H4 voor **Vorige** en **Volgende**. De noodrem zit op E1.
- De startgids is een controlelijst. De genummerde knoppen openen een menu. Controleer de standen in de cabine voordat je een schakelaar bedient. De demo start rijklaar.
- **Rijden** (F1) toont waar mogelijk ±1 en ±10 procentpunten. Gebruik de volgende pagina voor de oorspronkelijke stappen. Bij vaste standen gebruikt RailDeck de beschikbare inkepingen. Na overname door een fysieke TSC-X-hendel wordt de overeenkomstige bediening alleen afleesbaar. Bij loskoppelen komt ze terug.
- **Boekje** in de bovenbalk maakt een afdrukbare momentopname van de gekozen trein. Kies eerst de taal en de trein. Het boekje bevat dezelfde kleuren, pictogrammen, treinafbeeldingen en navigatiestrepen als de toetsen op het deck. Kies bij het afdrukken voor kleur. Druk in de browser af of sla op als PDF. A1 is linksboven, H4 rechtsonder. Volg de knopnamen van links naar rechts. **Menu (A1) → Volgende (H4)** opent de tweede menupagina. **Volgende (H4) ×2** betekent tweemaal op Volgende drukken.
- **Licht** bevat extra schakelaars per cabine. Op de SNG kun je bijvoorbeeld de treinverlichting en leeslamp bedienen. Op de Koploper zijn ook de afzonderlijke seinlampen beschikbaar.
- **Beveiliging** groepeert functies voor onder meer ATB, PZB en AWS. Op de Koploper en de SNG vraagt **ATB aan** alleen om inschakelen. De knop geeft pas **Actief** aan als TSW de werking bevestigt. **ATB kwit** op de Koploper bedient het afzonderlijke bevestigingscontact. Bij andere treinen kan de beveiligingstoets een schakelaar omzetten.
- **Standen** biedt snelle keuzes voor directe hendels. **Meters** toont onder meer snelheid, luchtdruk en de volgende beperking als de gegevens beschikbaar zijn.

De demo gebruikt een fictieve lijn met snelheidswisselingen. De versnelling en remvertraging verschillen per voertuiggroep. De beveiliging is een vereenvoudigd oefenmodel. Camera- en HUD-toetsen tonen alleen feedback. Gebruik **Opnieuw** voor een verse rit.

## Auto TSW

Kies **Auto TSW**. Met **Start TSW** op het hoofdmenu start de Steam-versie met `-HTTPAPI`. Wie het spel apart opent, voegt `-HTTPAPI` toe bij de Steam-startopties van TSW 7. Start het spel opnieuw als deze optie net is toegevoegd. Ga op de bestuurdersstoel zitten en laat TSW op de voorgrond staan.

RailDeck volgt de klasse, het voertuignummer en waar beschikbaar de actieve cabine via het lokale adres `127.0.0.1:31270`. Het leest de door het spel aangemaakte CommAPIKey lokaal. Deel de sleutel nooit. Auto wisselt de bediening bij een ander voertuig. Bij een onbekend type verschijnt de basisbediening. De virtuele hendels dienen in Auto als uitlezing. Bedienen doe je dan via de fysieke apparaten.

De Koploper heeft een eigen koppeling. Bij de overige profielen gebruikt RailDeck directe hendels en extra verlichting zodra de API de benodigde namen, schrijfbaarheid en waarden bevestigt. Per hendel is er een terugval op TSW-toetsen. **Via toets** betekent dat de bediening relatief werkt. De fysieke stand en de stand in het spel kunnen dan verschillen. Een gecombineerde hendel gebruikt dezelfde as voor tractie en remmen. Bij ontbrekende data kunnen meters leeg blijven.

### In de cabine

- **Koploper** — Houd bij stilstand in neutraal **Basis aan** één seconde vast. Schakel **ATB aan** in en controleer de indicatie. Gebruik bij een vergrendelde remhendel **Rempen**. Kies een rijrichting voordat je tractie geeft. **Rem los** controleert of de remhendel vanuit stand 7 op stand 6 blijft hangen. Alleen in die tussenstand probeert RailDeck de opdracht nog één keer. Controleer de remdruk voordat je vertrekt.
- **SNG** — Kies **Opstart → Sleutel** en daarna **Beveiliging → ATB aan**. De deurknoppen volgen de terugmelding van de deuren aan elke kant. De gecombineerde hendel kan op de overgang naar de rem blijven steken. RailDeck controleert de stand en herhaalt de gevraagde beweging daar zo nodig één keer.
- **Parkeerrem SNG** — Kies bij stilstand **Menu → SNG extra → Parkeer aan** of **Parkeer los**. De markering volgt de klepstand én de gemeten remkracht. **Vast** betekent dat de parkeerrem kracht levert en **Los** dat de remkracht nul is. Tijdens het omschakelen zie je **…**. Bij ontbrekende terugmelding blijven beide knoppen op **Druk** staan. Controleer dan de stand in de cabine.
- **ÖBB 1116 Taurus** — Zet bij stilstand de tractie op nul. Steek de rijrichtingshendel in via **Opstart → Sleutel**. Kies onder **Rijden** voor vooruit, neutraal of achteruit. Voor het uitnemen zet je de hendel eerst op **Opstart → Richting → Uit** en druk je nogmaals op **Sleutel**.
- **Rijrichting** — Bij onder meer de Class 150, 153 en 802 is uit een aparte stand naast neutraal. Zet de tractie op nul en kies de rijrichting bij stilstand. Waar TSW de standen doorgeeft, zie je de actieve keuze op het deck. Met **Richting +** en **Richting –** ga je per stap door de standen van het spel.
- **Class 220 Voyager** — Blijf stilstaan en zet de tractie op nul. Staat de rijrichting op uit, kies dan **Opstart → Max. rem → Sleutel** als de sleutel nog uit is. Kies vervolgens **Min. rem** en onder **Rijden** eerst **Neutraal**, dan **Vooruit** of **Achteruit**. Controleer de pijl op de HUD. De rem verandert alleen op jouw commando. De knop **Min. rem** zet de hendel op 20% rem. Die stand is bij deze trein nodig voor het wisselen van richting. Kies vóór vertrek **Rem los** en geef pas dan tractie.
- **Class 220 oefenen** — In de demo staat de trein al vooruit met de sleutel in. Probeer eerst het afsluiten. Vervolgens kun je de hele opstartvolgorde oefenen.
- **Class 220 afsluiten** — Breng de trein tot stilstand. Kies **Rijden → Min. rem → Neutraal**, vervolgens **Opstart → Richting (Uit) → Max. rem → Sleutel**. Met **Seinen** op de lichtpagina doorloop je uit, merklicht, dag, nacht, de twee reservestanden, alarmsein en sluitsein.
- **Seinpost** — Op de Koploper bedienen de toetsen voor de treindienstleider het cabinecontact. Op de andere profielen opent **Seinpost** het interactiemenu. Kies daar de treindienstleider. De **Zoemer** op de Class 220 is een afzonderlijk contact.
- **Parkeerrem BR 146.2 en 185** — Kies **Techniek → Parkeer aan** of **Parkeer los** met de trein in stilstand en de dienstrem aangelegd. Zodra TSW beide cabineknoppen aanbiedt, vervangen ze de algemene handremtoetsen. Controleer de klepstand en remkracht via **Vast** of **Los**. Bij **…** verandert de rem nog. Een geloste parkeerrem geeft op zichzelf geen toestemming voor tractie.
- **ICE 3M, ICE T en Talent 2** — Als de cabine de rijrichting rechtstreeks doorgeeft, zie je drie standen. De middenstand is **Uit** op de ICE en **Neutraal** op de Talent 2. Bij **Nul** op de ICE controleert RailDeck of de tractiehendel voorbij Min is gegaan.
- **Duitse treinen** — Waar beschikbaar bedienen **PZB** en **Sifa** de eigen schakelaars van de trein. De stand van een schakelaar is geen controle van de volledige beveiliging. Houd veercontacten als **Wachsam**, **Vrijgeven** en **Befehl** ingedrukt zolang dat nodig is.
- **Wissers** — Gebruik **Cabine** voor stappen omhoog en omlaag. De parkeerstand staat op een eigen positie bij de ICE T, ICE 3M, BR 425, de 766 en de Londense metro.
- **Londense metro uit 1972** — Open **Opstart**. Zet bij stilstand de stuursleutel, stuurstroom en rijsleutel aan. Kies **Inter** en activeer de dodemansknop. Vanuit **Afsluiten** bereik je via **Noodstand → Dienstrem → EP max** het gewone rembereik. Controleer elke stand in de cabine. Bij de speciale remstanden blijft de fysieke as buiten gebruik. De rode **Noodrem** staat in de XL-proefversie op E1.
- **Amerikaanse remhendels** — Bij een ondersteunde automatische rem toont **Opstart** de standen **Dienstrem**, **Suppression** en **Handle off** apart. De fysieke remas gebruikt alleen het normale rembereik. Kies bij stilstand eerst **Dienstrem** als de hendel in Handle off staat.
- **NJT ALP-46, ALP-45DP en Multi-Level** — De remas kiest een klepstand. Van laag naar hoog zijn dat lossen, vasthouden, lap en dienstrem. De druk hangt af van de tijd in de gekozen stand. Op de ALP-46 deelt de tractiehendel zijn bereik met de dynamische rem.
- **NJT Arrow III** — De rijrichting en tractie delen één hendel. Gebruik in de neutrale stand **Opstart → Sleutel** om de bedieningsstekker te plaatsen. Kies bij stilstand de richting onder **Rijden**. De tractieas blijft aan die kant van de hendel. Zet voor een richtingswissel eerst de tractie op nul en kies dan neutraal.

- **DB 766 en 766 TTC** — Blijf stilstaan met de tractie op nul. Kies **Opstart → Max. rem** en zet **Remsleutel** aan als die uit staat. Met **Sleutel** plaats je afzonderlijk de rijrichtingshendel. Kies de rijrichting en controleer de remdruk. Los eerst de rem tot de rijstand voordat je tractie geeft. In de demo staat de remsleutel al aan.

- **Elektrische rem op BR 146.2, BR 185 en 766** — Onder **Techniek** zet je de elektrische rem per stand hoger of lager. Kies **Dyn. los** om deze rem afzonderlijk te lossen. Controleer beide hendels. De elektrische rem kan blijven staan terwijl de treinrem al in de rijstand staat.
- **Wegrijden met de BR 146.2** — Controleer met de dienstrem aangelegd en de tractie op nul of de parkeerrem los staat. Kies **Dyn. los** en controleer de aanduiding. Los bij vertrek ook de treinrem. Wacht tot de remdruk voldoende is gedaald. Bij onze proef met RE 50 wachtten we ongeveer 22 seconden voordat we tractie gaven. De beide remindicaties op het hoofdmenu openen de juiste bedieningspagina zonder zelf een rem te verzetten.
- **BR 143 en BR 111** — Kies bij stilstand en nul tractie **Opstart → Max. rem** en controleer beide sleutels. Op de 143 kies je een doelsnelheid. Houd bij de 111 de tractieknop vast om op of af te schakelen, laat los om de stand vast te houden en kies **Nul** om uit te schakelen.
- **BR 425** — Kies **Opstart → Sleutel** om van Uit naar Neutraal te gaan. Kies de richting onder **Rijden**.
- **ÖBB 4024** — Kies **Opstart → Sleutel → Stuurstand** en daarna de rijrichting. Om af te sluiten zet je de richting op Uit, schakel je de stuurstand uit en neem je de sleutel uit.

### SNG · bestemming kiezen

**Demo** — Kies **Menu → Bestemming → Stel 1 → Wijzigen**. De letters verschijnen automatisch. Kies **Z → Stations → Zwolle**. Na de keuze blijft Stel 1 geselecteerd. Druk meteen op **Herstellen** om Groningen weer te tonen. Nog een keer op **Stel 1** drukken heft de selectie op.

**Auto** — Volg de aanwijzingen op het scherm in de cabine.

1. Zet de trein stil. Open op de SNG het **linker scherm met Bestemming** in de vergrote schermweergave van TSW. Vanuit de normale zitplaats kom je er met **1** en driemaal **pijl links**. Klik op het scherm om het uit te vergroten. Gebruik zo nodig de rechtermuisknop voor de muiscursor.
2. Kies **Menu → Bestemming** op het deck. Controleer zelf dat het juiste scherm voor je staat. TSW meldt dát een digitaal scherm actief is, maar geeft niet door welk scherm dat is.
3. Kies het stel dat je wilt aanpassen en controleer de gele markering. Druk **Wijzigen → A – Z** en kies een beginletter. Via **Stations** selecteer je de overeenkomstige positie op het scherm van de trein. Tel van links naar rechts, zes per rij. Bij **Z** staat Zwolle op positie **2**. Controleer de nieuwe bestemming op de trein.
4. Kies op **Stations** de knop **Terug**. Selecteer het stel alleen als de markering verdwenen is en druk **Herstellen** voor de automatische dienstbestemming. De knop **Bron** toont de gemelde handmatige of automatische stand van de huidige cabine.

De stationsnaam is geen schrijfbaar API-veld. Elke schermtoets stuurt één gerichte muisklik in het actieve spelvenster. Houd de muis daarbij stil. De posities zijn afgestemd op het vergrote SNG-scherm bij twee gekoppelde stellen. Controleer de positie bij een andere samenstelling, schermverhouding of spelversie. Het deck voert geen zoekopdrachten zelfstandig uit. In de demo kun je met twee stellen en een oefenlijst werken zonder dat RailDeck muisinvoer verstuurt.

De toetsbediening gaat uit van de standaardindeling. Controleer de remrichting bij stilstand in de TSW-toetsinstellingen. Voor aparte automatische remmen gebruikt de terugval apostrof voor meer en puntkomma voor minder rem. Pas zo nodig `relative()` in `src/cab.py` aan. Zie ook de [bedieningsgids van Dovetail](https://support.dovetailgames.com/hc/en-us/articles/36105734473234-Train-Sim-World-Controls-Guide).

## TSC-X

De virtuele TSC-X heeft drie hendels en elf knoppen. Probeer de twee virtuele panelen samen in de demo. De app leest een fysieke joystick via Windows WinMM en heeft geen Stream Deck nodig om te rijden.

Op de fysieke TSC-X kun je vijftien functies toewijzen. **Sleutel**, **Vooruit**, **Neutraal / uit** en **Achteruit** zijn optioneel. Gebruik ze één voor één bij stilstand, met de tractie op nul. Bij sommige treinen is de middenstand **Uit**. Als een rechtstreekse koppeling ontbreekt, gebruik je de hendel in de TSW-cabine. De vier extra knoppen sturen geen sneltoetsen.

1. Sluit de controller aan en open **Kalibreer**. Selecteer zo nodig de juiste joystick. Controleer of de meters op de hendels reageren.
2. Wijs de assen toe. Leg de ruststand en uiterste stand per hendel vast. Leer de gewenste knoppen door ze in te drukken. Schakel de fysieke bediening in en sla op.
3. Probeer eerst de demo. Na aansluiten en bij een treinwissel neemt RailDeck de eerste asstanden als uitgangspunt. Breng een absolute hendel eerst naar de stand die je op het scherm ziet. Beweeg hem daarna om over te nemen.
4. Schakel dubbele toewijzingen in andere controllerprogramma’s uit. Laat één toepassing per hendel de opdrachten naar het spel sturen.

Bij een gecombineerde tractie- en remhendel in TSW krijgt de rem voorrang als je beide fysieke assen beweegt. Breng na het remmen de tractiehendel eerst terug naar nul voordat je weer vermogen vraagt.

De toewijzing is lokaal en gedeeld. RailDeck vertaalt die naar de gekozen trein. De derde as bedient de locrem. In Auto moet TSW een afzonderlijke locrem met een geldige stand melden. Een aantal Amerikaanse locomotieven heeft een directe koppeling. Bij de overige locomotieven werkt de as met relatieve toetsen. Op een gedeelde tractiehendel van de AC4400, ALP-45DP, NJT Multi-Level en Tri-Rail moet de dynamische rem eerst naar de neutrale stand voordat RailDeck tractie overneemt. Documentatie van de fabrikant staat bij [Sim Workshop](https://www.simworkshop.net/products/tsc-x-train-simulator-controller).

## Stream Deck XL

De fysieke koppeling is bedoeld voor de XL met 32 toetsen en USB-ID `0fd9:008f`. Sluit andere programma’s die hetzelfde deck bedienen. RailDeck probeert na loskoppelen opnieuw verbinding te maken. Zonder XL blijven het venster en een ingeschakelde TSC-X beschikbaar. In **Deck** kun je de helderheid wijzigen. Houd **Deck uit** twee seconden ingedrukt om af te sluiten.

## Een trein aanvragen

Mis je een locomotief of treinstel? [Dien een verzoek in op GitHub](https://github.com/smokkelaar/RailDeck/issues/new?template=train_request.yml) of stuur mij een bericht in **#tsw7** op [Discord](https://discord.gg/XTkCwmTa97). Vermeld bij voorkeur de exacte DLC, route en dienst.

Als ik de DLC nog niet heb, kun je die op Steam aan mij cadeau geven. Zo kan ik de bediening toevoegen, testen en onderhouden. Stuur me eerst een bericht op Discord of GitHub om te controleren welke uitbreiding nodig is en dubbele aankopen te voorkomen. Daarna kun je me toevoegen via [mijn Steam-profiel](https://steamcommunity.com/id/smokkelaar/).

Een cadeau is vrijwillig. Plaats geen codes of persoonlijke gegevens in een openbaar bericht.

## Controle en ontwikkeling

De [ontwikkelgids](DEVELOPMENT.md) wijst de weg naar de broncode in `src/`, de tests in `tests/` en de [Windows-installer](../installer/README.md). De offline tests gebruiken gesimuleerde TSW-antwoorden en joystickrapporten. Voor de fysieke TSC-X en de werking van individuele cabinefuncties tijdens het rijden zijn nog praktijktests nodig.

Instellingen en het lokale logboek staan in `%LOCALAPPDATA%\RailDeck`. Bij een probleem zijn treintype, route, cabinezijde, bedieningsmodus en het resultaat van de toets nuttig. Laat sleutels, gebruikersnamen, saves en spelbestanden weg.

Onafhankelijk hobbyproject voor simulatie. Niet verbonden aan Dovetail Games, Elgato of Sim Workshop.
