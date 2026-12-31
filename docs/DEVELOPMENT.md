# Working on RailDeck

[Home](../README.md) · [Train guide](TRAINS.md) · [Build for Windows](../installer/README.md) · [Signing](CODE_SIGNING.md)

## Run from source

Use Windows x64 and Python 3.12 with Tcl/Tk. From the repository root, `Start.cmd --demo --screen` creates a virtual environment on the first run. For a manual setup in PowerShell, run the following.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe src\app.py --demo --screen
```

RailDeck runs one instance per session. After a screen-only demo, close RailDeck completely and run `.\Start.cmd --demo` to connect hardware or `.\Start.cmd --auto` to drive in TSW. Launching again while the window is open keeps the existing hardware mode.

## Where to make a change

| Area | Source |
| --- | --- |
| Window and virtual levers | [app.py](../src/app.py), [virtual.py](../src/virtual.py) |
| Train detection | [profiles.py](../src/profiles.py), [inventory.json](../src/inventory.json) |
| Pages, key positions and artwork | [cab.py](../src/cab.py), [layout.py](../src/layout.py), [keyart.py](../src/keyart.py) |
| Find and highlight a control | [finder.py](../src/finder.py), [finder_window.py](../src/finder_window.py) |
| TSW connection and cab discovery | [simulator.py](../src/simulator.py), [discover.py](../src/discover.py) |
| Commands, feedback and keyboard fallback | [controller.py](../src/controller.py), [windows_io.py](../src/windows_io.py) |
| Handles and lighting | [handles.py](../src/handles.py), [lamps.py](../src/lamps.py) |
| German speed selectors, tap changers and shunting desks | [german_cabs.py](../src/german_cabs.py) |
| British passenger door contacts, active side and door interlock | [doors.py](../src/doors.py) |
| On-demand readings for up to 16 cars from CurrentFormation | [door_scan.py](../src/door_scan.py) |
| Safety systems, wipers, horns and buzzers | [protection.py](../src/protection.py), [signals_cab.py](../src/signals_cab.py) |
| SNG destination controls | [pis.py](../src/pis.py), [pis_demo.py](../src/pis_demo.py) |
| Shared actions and practice model | [desk.py](../src/desk.py), [demo.py](../src/demo.py) |
| USB deck and joystick | [device.py](../src/device.py), [tscx.py](../src/tscx.py), [calibration.py](../src/calibration.py) |
| Translations | [i18n.py](../src/i18n.py), [deck](../src/locale_deck.py), [messages](../src/locale_messages.py), [TSC-X](../src/locale_tsc.py) |
| Version and packaging | [release_version.py](../src/release_version.py), [build.py](../installer/build.py), [RailDeck.nsi](../installer/RailDeck.nsi) |

## Add or change a profile

1. Match the exact vehicle class from TSW to a profile. Check every cab and route variant separately. Reuse an existing profile only when its controls and ranges match.
2. Keep the profile identifier consistent across the catalogue, inventory and control mappings. Some internal names are Dutch keys used by saved settings and translations. Translate labels through the locale files.
3. Check each contact's actual range, neutral position and feedback. Verify momentary contacts return on release. Keep direction changes, start-up procedures and emergency positions separate from normal axis movement.
4. Add offline tests, regenerate the train guide and review the diff. When adding a profile, update the expected catalogue counts in the self-test, tests and README.
5. In TSW, record the route, service, vehicle variant and active cab. Check the detected profile and the controls at rest. Test driving separately with a clear route and working brakes. Verify movement, return to idle, braking and a complete stop. For a keyboard fallback, observe the result in the game. A button label or a queued command alone is insufficient evidence.

## Offline checks

The [Windows workflow](https://github.com/smokkelaar/RailDeck/actions/workflows/windows.yml) runs these checks on pushes to `main` and pull requests. It has read-only access to the repository and does not sign or publish builds. Live game tests are tracked separately in [Live test coverage](TESTING.md).

Run these commands from the repository root. They require no active TSW session or USB device.

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -v
.\.venv\Scripts\python.exe -B src\app.py --self-test
.\.venv\Scripts\python.exe -B tools\train_catalog.py --check
```

To rebuild [the train guide](TRAINS.md) from the current mappings, run `.\.venv\Scripts\python.exe -B tools\train_catalog.py`. Edit the generator for changes to the guide's wording or structure.

### Preview a page

Run `python -B tools/deck_preview.py --coupled-example` to render the Class 802 door check from a fixed sample. Use `--language nl` to preview a different language.

Run `.\.venv\Scripts\python.exe -B tools\deck_preview.py` to regenerate the English home page preview with the demo and the same 32 key frames as the deck. To inspect another page without changing the README asset, pass `--train "XC Class 220 Voyager" --page opstart --language en --out voyager.png`.

## Keep local data private

Settings and the rolling log live in `%LOCALAPPDATA%\RailDeck`. For a [control report](https://github.com/smokkelaar/RailDeck/issues/new?template=control_bug.yml), give the profile, route, cab, mode, action and observed result. Leave out API keys, usernames, raw logs, saves, DLC files, signing credentials and personal information.
