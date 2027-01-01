# RailDeck

Developed and maintained by **Sebastiaan Tol** ([smokkelaar](https://github.com/smokkelaar)).

Copyright (C) 2026-2027 Sebastiaan Tol. RailDeck is free software under the [GNU General Public License, version 3 only](LICENSE) (GPL-3.0-only), without warranty. Commercial use and resale are allowed. When distributing modified versions, keep them under GPLv3 and provide corresponding source as required by the license. Third-party components retain their own licenses. [Source and installers](https://github.com/smokkelaar/RailDeck/releases).

[![Windows checks](https://github.com/smokkelaar/RailDeck/actions/workflows/windows.yml/badge.svg?branch=main)](https://github.com/smokkelaar/RailDeck/actions/workflows/windows.yml)

**Drive Train Sim World 7 with a Stream Deck XL (2022), a TSC-X or both.** RailDeck switches controls when you change trains. Try the entire fleet with a mouse in the offline demo.

[**Download for Windows x64**](https://github.com/smokkelaar/RailDeck/releases/latest) · [Quick start](docs/QUICKSTART.md) · [Train guide](docs/TRAINS.md) · [Nederlandse handleiding](docs/README.nl.md)

The guide follows the current source code. See the [release notes](https://github.com/smokkelaar/RailDeck/releases) for changes included in each Windows installer.

> **Questions about this repository?** Join [Server of Smokkelaar](https://discord.gg/XTkCwmTa97) and use `#tsw7`. Dutch and English are welcome.

![The 32 keys of the English main menu during an offline NS Koploper run at 56 km/h](docs/assets/deck-en.png)

## Your first drive

1. **Install** on Windows 10 or 11 x64. Open [Releases](https://github.com/smokkelaar/RailDeck/releases/latest), choose the file ending in `Windows-x64-Setup.exe` and select a language. The installer includes Python. Close RailDeck first when updating.
2. **Practise offline** from **Start → RailDeck Demo**. Drag **Power** up, watch the speed on key 2, press **Idle** and apply **Train brake**. Choose **Trains → country → train** to switch cabs.
3. **Connect your controls** using the [hardware guide](docs/QUICKSTART.md#connect-your-hardware). RailDeck looks for the XL with USB ID `VID_0FD9&PID_008F`. You can also calibrate a TSC-X to use on its own or alongside the XL.
4. **Drive in TSW** from **Start → RailDeck Auto**. Choose **Start TSW** or add `-HTTPAPI` to the game's Steam launch options and restart TSW. Sit in the driver's seat and keep the game in the foreground.

The current Windows installer is **unsigned**. A matching SHA-256 file is available under Assets. [Check your download](docs/QUICKSTART.md#check-your-download) · [Signing preparation](docs/CODE_SIGNING.md)

Switch languages in **Menu → Deck → Language**. RailDeck remembers your choice.

English · Nederlands · Deutsch · Français · Español · 简体中文 · 日本語

## Which trains are included?

[**46 profiles covering 77 cab classes**](docs/TRAINS.md#find-a-train). The guide lists the deck label, vehicle variants, route packs and available controls for each train.

| Country | Profiles | Examples |
| --- | ---: | --- |
| [Netherlands](docs/TRAINS.md#netherlands) | 2 | NS ICMm3 Koploper, SNG3 Sprinter |
| [Germany](docs/TRAINS.md#germany) | 14 | ICE 3M, ICE T, Talent 2, BR 146.2, BR 185, DB 766 |
| [Austria](docs/TRAINS.md#austria) | 2 | ÖBB 1116 Taurus, ÖBB 4024 Talent |
| [Great Britain](docs/TRAINS.md#great-britain) | 11 | Class 220 Voyager, Class 153, GWR 802, 1972 Tube Stock, Stanier 8F |
| [United States](docs/TRAINS.md#united-states) | 17 | MBTA HSP46, NJT Arrow III, CSX AC4400CW, Tri-Rail Rotem |

[Find trains by route](docs/TRAINS.md#route-index) · [Compare controls](docs/TRAINS.md#control-guide) · [Cab procedures](docs/QUICKSTART.md#cab-procedures) · [Live test results](docs/TESTING.md)

Demo uses simplified physics and a fictional route. Live driving requires TSW 7 and the matching content. RailDeck includes no game files or DLC.

## How the controls work

**Looking for a switch?** In the RailDeck window, press **Ctrl+F**, type a name such as **parking brake** or **ATB** and select **Show key**. RailDeck opens the page and outlines the key on the XL and the screen for six seconds. This does not operate the train.

**Menu** takes you back to one home screen. Open **Drive** for direction, doors and horn, **Lights** for the switches available in your cab or **Gauges** for live readings. On the Stream Deck XL, **Menu** (A1) shows the train and a numbered start guide. A top bar marks navigation. Columns F–H select menus and G4/H4 turn pages. **Emergency** stays at E1. Choose **Guide** in the window for a printable snapshot of the current train in your selected language.

[Download the illustrated guides](https://github.com/smokkelaar/RailDeck/releases/tag/v0.1.7) for 46 train profiles. Choose a language archive (en, nl, de, fr, es, zh or ja) or the complete set of 322 PDFs. Each guide includes a startup walkthrough, illustrated button paths and separate simulated TSW and Demo layouts. Check the actual cab before changing a switch.

In Auto, RailDeck reads the active vehicle through the local TSW API at `127.0.0.1:31270`. It matches the vehicle class, checks the active cab where available and selects the corresponding controls. An unknown train gets basic controls. The connection key stays on your computer.

- Direct controls can operate switches such as passenger lighting on supported trains. When a grey key shows **Keyboard**, use the **+** and **−** keys marked **Key** or **Combined** to send TSW’s default shortcuts. A reading can stay blank when TSW provides no feedback.
- The [SNG destination screen](docs/QUICKSTART.md#sng-destination-display) uses individual clicks on the enlarged in-game display. Check the screen and formation before sending a command.
- A recognised train can still have untested variants, shortcuts or functions during motion. The virtual TSC-X has been tested with simulated input. Physical calibration still needs verification on a real unit.

## Request a train

Missing a locomotive or a route variant? [Open a train request](https://github.com/smokkelaar/RailDeck/issues/new?template=train_request.yml) or message me in **#tsw7** on [Discord](https://discord.gg/XTkCwmTa97). Include the exact train, route or DLC and a service I can use to test it.

If I don't own the DLC, you can **gift it to me on Steam** to help me add, test and maintain the profile. Please contact me on Discord or GitHub first so we can check the exact add-on and avoid duplicates. You can then add me through [my Steam profile](https://steamcommunity.com/id/smokkelaar/).

Gifts are optional. Keep gift codes and personal details out of public issues.

[Report a control problem](https://github.com/smokkelaar/RailDeck/issues/new?template=control_bug.yml)

## Work on RailDeck

| Folder | Contents |
| --- | --- |
| [src](src/) | Windows app, train profiles, controls, API connection and translations |
| [docs](docs/) | Setup, cab procedures, train catalogue, live tests and signing guide |
| [tests](tests/) | Offline checks with simulated cabs and controllers |
| [tools](tools/) | Train guide and deck preview generators |
| [installer](installer/) | Windows packaging and signing tools |

With Python 3.12 x64 and Tk installed, run `Start.cmd --demo --screen` to try the source version without hardware. The first run downloads dependencies into a local virtual environment. To try your hardware, close RailDeck completely and run `Start.cmd --demo`.

[Development and tests](docs/DEVELOPMENT.md) · [Build the installer](installer/README.md) · [Release history](https://github.com/smokkelaar/RailDeck/releases)

Independent simulator project. RailDeck is unaffiliated with Dovetail Games, Elgato and Sim Workshop.
