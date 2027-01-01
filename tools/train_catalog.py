"""Build the English train guide from the public profile and cab definitions.

Run "python -B tools/train_catalog.py" from the repository root, or add
"--check" to verify the committed guide without writing it. No game, hardware,
network, application settings or test logs are used.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
import json
from pathlib import Path
import re
import sys
import unicodedata

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "src"
OUTPUT = ROOT / "docs" / "TRAINS.md"
sys.path.insert(0, str(SOURCE))

import cab
import handles
import i18n
import lamps
import profiles
import protection
import signals_cab
import simulator

COUNTRIES = {
    "NL": "Netherlands",
    "DE": "Germany",
    "AT": "Austria",
    "GB": "Great Britain",
    "US": "United States",
}
TYPES = {
    "emu": "Electric multiple units",
    "dmu": "Diesel multiple units",
    "dual-unit": "Bi-mode multiple units",
    "metro": "Underground trains",
    "electric": "Electric locomotives",
    "dual-loco": "Dual-mode locomotives",
    "diesel": "Diesel locomotives",
    "steam": "Steam locomotives",
    "cab": "Driving trailers and cab cars",
}
# Inventory rows with more than one cab class. Keep the two ends of a unit
# together and use the distinguishing part of each public class identifier.
ENDS = {
    "ICMm 3": ("sBk", "mBfk"),
    "SNG 3": ("mBk", "mABk"),
    "ICE T": ("TW 0", "TW 5"),
    "ICE 3M": ("End car 0", "End car 5"),
    "BR 442": ("T1", "T2"),
    "BR 425": ("Base cab", "Rear cab"),
    "ÖBB 4024": ("T1", "T2"),
    "XC 220": ("DMSL", "DMF"),
    "TfW 150/2": ("DMS", "DMSL"),
    "GWR 150/2": ("DMS", "DMSL"),
    "LU 1972": ("Mk II 32", "Mk II 35"),
    "802 ×5": ("DPTF", "DPTS"),
    "802 ×9": ("DPTF", "DPTS"),
    "Arrow III": ("B car", "Cab car"),
    "323 TTC": ("DMS A", "DMS B"),
}
# English presentation only. The inventory remains authoritative for packs.
SOURCES = {
    "Spoorlijn Zwolle – Groningen": "Zwolle – Groningen",
    "DB BR 294 · Dresden – Leipzig": "DB BR 294 for Dresden – Leipzig",
    "Schnellfahrstrecke Köln – Aachen": "Köln – Aachen high-speed line",
    "Class 220 Voyager · Riviera Line": "Class 220 Voyager for the Riviera Line",
    "NJT ALP-45DP · Morristown": "NJT ALP-45DP for Morristown",
}


def slug(value):
    ascii_text = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode()
    return re.sub("[^a-z0-9]+", "-", ascii_text.lower()).strip("-")


def category(p):
    if p["dual"]:
        return "dual-unit" if p["kind"] == "emu" else "dual-loco"
    return p["kind"]


def title(p):
    return i18n.tr(p["name"])


def train_id(p):
    return "train-" + slug(title(p))


def link(p, label=""):
    return f'[{label or title(p)}](#{train_id(p)})'


def deck(p):
    short, tag = p["short"], p["tag"]
    return f'**{short}** · {tag}' if tag in ("YN2", "YN3b") else f'**{short}**'


def source(name):
    return SOURCES.get(name, name)


def list_text(items):
    return " · ".join(items)


def check(condition, message):
    if not condition:
        raise ValueError(message)


def inventory():
    rows = json.loads((SOURCE / "inventory.json").read_text("utf-8-sig"))
    grouped = defaultdict(list)
    actors = set()
    for entry in rows:
        p = profiles.BY_NAME[entry["name"]]
        aliases = [a for a in entry["aliases"] if a in p["aliases"]]
        check(aliases, f'No matching cab class for {entry["name"]}')
        check(all(profiles.identify(a) is p for a in aliases), f'Wrong profile for {aliases}')
        if len(aliases) > 1:
            check(len(ENDS.get(p["short"], ())) == len(aliases),
                  f'Check cab variants for {entry["name"]}')
        grouped[p["name"]].append((source(entry["dlc"]), aliases))
        actors.update(aliases)
    check(set(grouped) == set(profiles.BY_NAME), "Incomplete profile inventory")
    check(actors == {a for p in profiles.CATALOG for a in p["aliases"]}, "Missing cab classes")
    return grouped, len(actors)


def snapshot(p, actor, side):
    """Offer the layout every mapped control, with a known desk and no I/O."""
    levers = handles.for_cab(actor, side)
    lights = lamps.for_cab(actor, side)
    if p["short"] == "SNG 3":
        special = dict(simulator.SNG)
    else:
        special = {
            **protection.for_cab(actor, side),
            **signals_cab.for_cab(actor, side),
            **handles.direction_controls(p["short"], side, actor),
        }
    nodes = {**levers, **lights, **special}
    d = {"class": actor, "_profile": p, "speed": 0.0, "_id": (1,actor,"guide",side),
         "_nodes": {n: v[0] for n, v in nodes.items()}}
    for field, mapping in (("_handles", levers), ("_lamps", lights), ("_special", special)):
        d[field] = {n: v[1] for n, v in mapping.items()}
    d.update({n: v[1][0] for n, v in nodes.items()})
    if "ReleaseLeft" in special:
        d.update(DoorFL=0, DoorBL=0, DoorFR=0, DoorBR=0, DoorInterlock=True)
    if p["icm"]:
        d.update(dict.fromkeys(simulator.CONTROLS, 0.0))
    if "CombinedHandle" in levers:
        d["CombinedHandle"] = handles.neutral(actor)
    if "MasterKey" in d:
        d["MasterKey"] = 1
    if "ArrowHandle" in d:
        d.update(ArrowPlug=1, ArrowHandle=.2)
    if "USCutInButton" in d:
        d.update(USCutInButton=0, BrakeOut=1)
    if "USLead" in d:
        d["USLead"] = 1
    if "Bell" in d:
        d.update(Bell=0,BellState=0)
    return d


@dataclass(frozen=True)
class Mapping:
    driving: tuple[str, ...]
    lighting: tuple[str, ...]
    safety: tuple[str, ...]
    shortcuts: tuple[str, ...]


def describe(p, actor, side):
    d = snapshot(p, actor, side)
    pages = {name: cab.build(name, p, d) for name in
             ("rijden", "opstart", "licht", "cabine", "safety", "techniek", "sng", "standen")}
    drive = pages["rijden"]
    start = pages["opstart"]
    safety = pages["safety"]
    short = p["short"]
    roles = {k.action[1] for page in pages.values() for k in page if k.action and
             k.action[0] in ("step", "set", "hold", "arrow", "valve", "tube_brake",
                             "voyager_min", "voyager_max")}
    if "USCabSetup" in roles:
        controls = cab.build("opstart", p, dict(d, USCabSetup=1))
        roles.update(k.action[1] for k in controls if k.action and k.action[0] == "set")
    if short == "BR 294":
        # Unlock and brake selection are visible in mutually exclusive states.
        for selected in ("", side):
            stand = {"LeftStand": selected == "L", "RightStand": selected == "R"}
            notches = cab.build("standen", p, dict(d, Desk294=stand, Engine294=False, lock=True))
            roles.update(k.action[1] for k in notches if k.action and k.action[0] in ("hold","set"))
    direct, protection_keys, shortcuts = [], [], []

    def keys(label, *buttons):
        actions = [k.action for k in buttons]
        if all(a and a[0] == "key" for a in actions):
            names = {";": "semicolon", "'": "apostrophe"}
            shortcuts.append(label + " " + "/".join(code(names.get(a[1], a[1])) for a in actions))

    if "CombinedHandle" in roles:
        direct.append("combined power and brake")
    elif short == "Arrow III" and "ArrowHandle" in roles:
        direct.extend(("shared direction and power handle", "train brake"))
    elif short == "8F TTC":
        import steam_cab
        check({"Throttle", "TrainBrake", "SteamSand", "Reverser", *steam_cab.ROLES} <= roles, "Missing steam controls")
        direct.extend(("regulator", "vacuum brake", "front and rear sanding", "cylinder cocks", "firebox door", "blower",
                       "small and large ejectors", "front and rear dampers",
                       "live and exhaust steam injectors with separate water valves"))
    else:
        if "Throttle" in roles:
            direct.append("speed selector" if short == "BR 143" else "power")
        if "TapChanger" in roles:
            direct.append("tap changer with run-up and hold")
        if "PBC294" in roles:
            direct.append("power and brake controller on Notches")
        if "Panel294" in roles:
            direct.append("control stand unlock")
        if "Choice294" in roles:
            direct.append("locomotive or train brake selector")
        if "Air294" in roles:
            direct.append("indirect brake cut-in")
        if "Start294" in roles:
            direct.append("engine start")
        if "Reset294" in roles:
            direct.append("traction lock release")
        if "Valve363" in roles:
            direct.append("driver's brake valve on Notches")
        if "Power363" in roles:
            direct.append("power handle with run-up and hold")
        if "Reverser363" in roles:
            direct.append("spring-centred reverser")
        if "Panel363" in roles:
            direct.append("control stand switch")
        if "Loco363" in roles:
            direct.append("independent brake")
        if "TrainBrake" in roles:
            direct.append("train brake")
        if "BrakeRocker" in roles:
            direct.append("spring-centred train brake")
    if "LocoBrake" in roles:
        direct.append("independent brake")
    if "DynamicBrake" in roles:
        direct.append("electric brake")
    if pages["techniek"][11].action[:1] == ("shared_brake",):
        direct.append("[dynamic brake on the power handle](#us-brakes)")
    if "EmergencyValve" in roles:
        direct.append("emergency valve")
    if "DoorSide" in roles:
        direct.append("door side selector")
    if {"ReleaseLeft","ReleaseRight"} <= roles:
        direct.append("[door status by car](QUICKSTART.md#class-1502-153-and-802-doors)")
        open_right=cab.build("rijden",p,dict(d, DoorFR=1, DoorBR=1))
        if "CloseRight" in d:
            check(open_right[9].action==("hold","CloseRight",1,0) and not open_right[8].action,
                  "No side-specific close action")
            direct.append("left and right door release and closing")
        else:
            check(open_right[9].action==("hold","DoorClose",1,0), "No door close action")
            direct.append("left and right door release with a shared close button")
    if "TubeDirection" in roles:
        direct.extend(("control key and switch", "direction key and selector", "deadman button"))
    elif "ArrowPlug" in roles:
        direct.append("control plug")
    else:
        if "MasterKey" in roles:
            direct.append("master key")
        if "BrakeCutIn" in roles:
            direct.append("brake key")
        if "CabEnable" in roles:
            direct.append("cab activation")
        if "Reverser" in roles:
            direct.append("reverser with key-out" if short in ("CTC-3", "CTC-5", "BR 425") else "reverser")
    if "HornHigh" in roles:
        if short == "8F TTC":
            direct.append("whistle")
        elif short == "LU 1972":
            direct.append("two-way whistle")
        else:
            direct.append("high and low horns" if "HornLow" in roles else "horn")
    if "Buzzer" in roles:
        direct.append("buzzer")
    if "SequenceHorn" in roles:
        direct.append("crossing horn sequence")
    if "Bell" in roles:
        direct.append("exterior bell")
    if "Sander" in roles:
        direct.append("wheel slip/slide button" if short.startswith("802 ") else "sander")
    if "USCutInButton" in roles:
        direct.append("brake cut-in button and valve feedback")
    if "USCabSetup" in roles:
        direct.append("cab setup switch")
    if "USCutIn" in roles:
        direct.append("brake cut-in")
    if "USEngineRun" in roles:
        direct.append("engine run")
    if "USGenerator" in roles:
        direct.append("generator field")
    if "USControl" in roles:
        direct.append("control and fuel pump" if short in ("F40PH","SD40 TTC","GP38-2","SD40-2") else
                      "fuel pump" if short in ("Rotem","Palm Cloud") else "control switch")
    if "USFreight" in roles:
        direct.append("brake cut-in to Lead" if short=="AC4400" else "brake cut-in to Freight")
    if "USLead" in roles:
        direct.append("MU-2A to Lead")
    if "USTraction" in roles:
        direct.append("traction control cut-in")
    if "Wipers" in roles:
        direct.append("wipers")
    if {"ParkApply", "ParkRelease"} <= roles:
        direct.append("parking brake")
    if p["icm"]:
        direct.extend(("brake pin", "signaller contact"))
    if short == "SNG 3":
        direct.extend(("blinds", "brake test"))

    if any(k.action == ("enable_atb",) for k in safety):
        protection_keys.append("ATB enable")
    for role, name in (
        ("ATBAcknowledge", "ATB acknowledge"), ("ATBRelease", "ATB release"),
        ("DeadManFuse", "vigilance switch"), ("PZBSwitch", "PZB switch"),
        ("SifaSwitch", "Sifa switch"), ("PZBAck", "Wachsam"),
        ("PZBRelease", "Release (Frei)"), ("PZBOverride", "Befehl"),
        ("AWSSwitch", "AWS switch"), ("AWSAck", "AWS reset"), ("DSDSwitch", "DSD switch"),
        ("DRASwitch", "driver's reminder appliance"),
        ("AlertAck", "Sifa acknowledge" if p["safety"] == "PZB" else "alerter acknowledge"),
    ):
        if role in roles:
            protection_keys.append(name)

    keys("power +/−", drive[25], drive[24])
    keys("train brake +/−", drive[28], drive[27])
    keys("direction +/−", drive[16], drive[18])
    if start[8].action == ("key", "CTRL+W"):
        keys("master key", start[8])
    if not p["freight"]:
        keys("doors", drive[8], drive[9])
        if "ReleaseLeft" in d:
            keys("door shortcuts on Cab",pages["cabine"][16],pages["cabine"][17])
    keys("horn", drive[14])
    keys("wipers +/−", pages["cabine"][8], pages["cabine"][9])
    if p["safety"] == "PZB":
        keys("PZB switch", safety[8])
        keys("vigilance", safety[9])
        keys("Wachsam", safety[10])
        keys("Release (Frei)", safety[11])
        keys("Befehl", safety[12])
    elif p["safety"] == "AWS":
        keys("AWS switch", safety[8])
        keys("DSD switch", safety[9])
        keys("AWS reset", safety[10])
    elif p["safety"] != "Geen":
        keys("acknowledge", safety[10])

    if p["icm"]:
        lights = ("front, tail, dark and top presets", "individual lamps", "front dim",
                  "saloon", "cab", "door light", "gauges and dimmer", "indicators", "Night")
    else:
        lights = tuple(i18n.tr(k.label).replace("\n", " ") for k in pages["licht"][16:24] if k.action)
    return Mapping(tuple(direct), lights, tuple(protection_keys), tuple(shortcuts))


def compiled_entries(p, entries):
    """Require agreement before describing multiple cab classes together."""
    groups = defaultdict(list)
    for route, actors in entries:
        sides = ("L", "S") if p["short"] in ("153 PRM", "153 Lite") else ("F", "B")
        if p["short"] in ("BR 294", "BR 363"):
            sides = ("L", "R")
        variants = {describe(p, actor, side) for actor in actors for side in sides}
        check(len(variants) == 1, f'Split the cab descriptions for {title(p)} on {route}')
        groups[next(iter(variants))].append(route)
    return groups


# Reading notes for controls whose behaviour is easy to miss in a button list.
NOTES = {
    "ICMm 3": (
        "Stop, set power to **Idle**, select **Neutral** and hold **Start-up → Cab setup** for one second. "
        "Check the brake pin before releasing from step 7. On **Lights**, the three lamp buttons "
        "let you adjust a preset one lamp at a time."
    ),
    "SNG 3": (
        "Use **SNG extras** for the parking brake and blinds. The parking indicator combines "
        "valve position and brake force. For **Destination**, stop and enlarge the left cab display. "
        "Each command clicks a screen position, so check the selected unit and its destination in TSW."
    ),
    "DB 766": (
        "The four content sources share one RailDeck profile. The Training Center car has its own "
        "[766 TTC profile](#train-dabpbzfa-766-ttc)."
    ),
    "766 TTC": (
        "Choose this entry for the Training Center driving trailer. The [route versions]"
        "(#train-db-766-2-dbpbzfa) appear under a separate deck key."
    ),
    "BR 143": (
        "The speed selector has Off, On and target speeds up to 120 km/h. The two routes have different brake steps. "
        "Only the Dresden – Riesa mapping includes the signal buzzer."
    ),
    "BR 111": (
        "Hold the power keys to run up or down. Release for Hold and select Idle for Off. "
        "The wiper selector has a park position."
    ),
    "BR 146.2": (
        "With the service brake applied at a standstill, look under **Systems** for the parking brake. "
        "Both cab buttons must be available. The [Training Center locomotive](#train-br-146-2-ttc) has a separate profile."
    ),
    "146 TTC": (
        "Use **Systems** for the parking brake when both contacts are available. "
        "For Dresden routes, see the [route locomotive](#train-db-br-146-2)."
    ),
    "BR 185.2": (
        "Wait for the active end to be identified. With the service brake applied at a standstill, "
        "use **Systems** for the parking brake. Check the indicated force before moving."
    ),
    "BR 185.5": (
        "The MRCE version has its own profile. The parking brake controls appear under "
        "**Systems** when both contacts are available."
    ),
    "BR 363": (
        "When TSW identifies the left or right desk, **Notches** shows its direct controls. Press **Panel** "
        "once before choosing a direction. It lights up while that desk is active. Hold **Power +** to run up. "
        "Releasing it holds the power. The independent brake keeps its pressure until you hold **Loco brake −**. "
        "Without an identified desk, power and braking use step keys. The six front and rear lamps are mapped separately."
    ),
    "BR 294": (
        "The driving strip uses step keys. On **Notches**, check the side shown on **Panel**. "
        "A seat can be occupied while both control stands are locked. With the locomotive stopped and "
        "secured, hold **Panel** to request control. A green indicator confirms the active stand. "
        "Select **Loco brake** or **Train brake** and check the cab indicator. "
        "**Release** releases the brake and reduces power. See [setting up the BR 294](QUICKSTART.md#br-294)."
    ),
    "ICE T": (
        "The centre direction position is **Off**. Check the traction handle when selecting **Idle**, "
        "especially if it stops at Min."
    ),
    "ICE 3M": (
        "The centre direction position is **Off**. Select **Idle** and check the cab handle before "
        "changing direction. The two brightness pairs control gauges and indicators independently."
    ),
    "BR 442": (
        "The centre position is **Neutral**. RailDeck selects the matching reverser for the route version."
    ),
    "BR 425": (
        "The selector has a separate Out position. Use **Start-up → Master key** to choose neutral "
        "from Out, then choose a direction under **Drive**. Look for the wiper park position on **Cab**."
    ),
    "ÖBB 1116": (
        "At a standstill with power at idle, use **Start-up → Master key** to insert the reverser handle. "
        "Select **Neutral**, then **Forward**. Check **Systems → Dyn. brake** separately. The first power step "
        "is **Min**. Use **Start-up → Direction** to select **Off** before removing the handle. "
        "The **Override** key uses the game binding for Befehl."
    ),
    "ÖBB 4024": (
        "Stop with full service braking. Insert **Master key**. Check **Enable cab** against the HUD. "
        "If the cab is inactive, operate the switch with the direction set to Off, then recheck the key. "
        "Choose **Drive → Forward**, then **Start-up → Brake handle → Drive**. Check the parking brake "
        "under **Systems**. **Left** and **Right** select a door release side. Press that side again to "
        "lock the doors. Check the actual door state in TSW. "
        "[Dovetail start-up guide](https://support.dovetailgames.com/hc/en-us/articles/28572793263250-Semmeringbahn-Gameplay-Guide)"
    ),
    "XC 220": (
        "At a standstill with the selector off and key out, choose **Full service → Master key → Min brake**. "
        "Select **Neutral** before **Forward**. Use **Min brake** again before changing direction. "
        "The buzzer and horn are separate controls."
    ),
    "153 PRM": (
        "RailDeck needs to identify the large (L) or small (S) desk. Match the light buttons to "
        "the desk letter. The PRM Lite vehicle has its own profile."
    ),
    "153 Lite": (
        "The large and small desks use distinct controls. If the direction or acknowledgement button "
        "is missing, check that TSW has identified the active desk."
    ),
    "TfW 150/2": (
        "Select the TfW entry for Cardiff. Its lighting bank includes a tail light control. "
        "The [GWR version](#train-gwr-class-150-2) has a different lighting bank."
    ),
    "GWR 150/2": (
        "The Riviera Line version has a headlight control in its lighting bank. "
        "For Cardiff, see the [TfW version](#train-tfw-class-150-2)."
    ),
    "LU 1972": (
        "On **Start-up**, select **Control key**, **Control** and **Reverser key** in order. "
        "Choose **Inter** and press **Vigilance**. The special brake positions are Shutdown, Emer. notch, "
        "Service, Lap and EP max. The physical axis takes over in the normal braking range."
    ),
    "802 ×5": (
        "Choose the five-car unit by its **×5** label. Direction Off and Neutral are separate positions."
    ),
    "802 ×9": (
        "The nine-car profile uses **×9**. The left and right reading lights have separate controls."
    ),
    "323 TTC": (
        "Off and Neutral are separate positions. The buzzer is a separate door-panel contact."
    ),
    "66 TTC": (
        "Once the active end is known, hold the brake keys to apply or release. Let go to hold "
        "the current pressure. Watch the cab gauges. The physical brake axis uses relative steps. "
        "The parking brake indicator follows its application in the simulator. An ellipsis means it is moving."
    ),
    "8F TTC": (
        "Stop with the regulator closed and both brakes fully applied. On Drive, select Neutral before changing "
        "direction. Forward and Reverse request 75%. The two Direction keys adjust the wheel in 5-point steps. "
        "Hold the front or rear sand key under Safety. Start-up has the ejectors and dampers. Systems has "
        "both injectors. The automatic fireman can move a control back."
    ),
    "CTC-3": (
        "Key-out is a position on the reverser. Select full service if the brake starts in Handle Off."
    ),
    "CTC-5": (
        "The reverser includes key-out. Check the selected direction and brake detent after leaving Handle Off."
    ),
    "HSP46": (
        "Drive has separate buttons for the manual horn and the crossing sequence. The independent brake is separate from the train brake."
    ),
    "F40PH": (
        "Drive includes the manual horn and bell. Cab has the horn sequence. The wipers use game bindings."
    ),
    "ALP-46": (
        "Return the shared power handle from dynamic braking to the power range before taking traction. "
        "The [NJT brake valve](#us-brakes) uses timed pressure changes."
    ),
    "ALP-45DP": (
        "Check the power handle before applying traction. The train brake is a [timed valve](#us-brakes) "
        "and the independent brake has a separate control."
    ),
    "Arrow III": (
        "In neutral, insert the control plug with **Start-up → Master key**. Select direction at a standstill. "
        "The first position selects direction. Further movement adds power. Return to idle and then neutral to reverse."
    ),
    "NJT ML": (
        "This cab car belongs to the US Content Pack entry in the catalogue. It uses the "
        "[NJT brake valve](#us-brakes)."
    ),
    "AC4400": (
        "With the reverser in Neutral, the cab blocks **Setup**. Select a direction at a standstill. "
        "In **Systems**, the first step from idle selects **Setup**. The next steps select B1 to B8. "
        "Use **Dyn. off** and check for idle before applying power."
    ),
    "GP38-2": (
        "Both liveries have separate train and independent brakes. Stop with power at idle. "
        "Check **Start-up → Master key** and insert the handle before choosing a direction. "
        "Neutral is the centre notch. The direction keys show **Locked** if the cab has not enabled the lever."
    ),
    "SD40-2": (
        "Insert the reverser handle before applying power. The [Training Center version]"
        "(#train-sd40-2-ttc) has a separate profile."
    ),
    "SD40 TTC": (
        "Insert the reverser handle first. The Training Center profile uses its own throttle and brake steps."
    ),
    "Rotem": (
        "Stop in neutral with full service applied and select **Start-up → Cab setup** before the control switches. "
        "Return the power handle to its traction range before using the power axis."
    ),
    "Palm Cloud": (
        "Use **Start-up → Cab setup** at a standstill in neutral with full service applied. Insert the handle before choosing a direction. "
        "The power axis is available only in the traction range."
    ),
}


def render_train(p, entries):
    short = p["short"]
    parts = [f'<a name="{train_id(p)}"></a>', "", f"#### {title(p)}", ""]
    routes = [name for name, actors in entries]
    details = [deck(p), ", ".join(routes)]
    if short in ENDS:
        details.append(" / ".join(ENDS[short]))
    elif len(p["aliases"]) > 1:
        details.append(f'{len(p["aliases"])} cab classes')
    if p["safety"] != "Geen":
        details.append(p["safety"])
    if short in handles.VALVE_STOPS:
        details.append("[Service brake positions](#us-brakes)")
    elif short in handles.LAP_BRAKES:
        details.append("[Brake valve](#us-brakes)")
    parts.extend([list_text(details), ""])
    groups = compiled_entries(p, entries)
    for mapping, names in groups.items():
        if len(groups) > 1:
            parts.extend(["**" + ", ".join(names) + "**", ""])
        if mapping.driving:
            parts.append("- **Direct driving controls** — " + list_text(mapping.driving))
        else:
            parts.append("- **Driving controls** — power and brake use TSW shortcuts")
        if mapping.safety:
            parts.append("- **Direct safety controls** — " + list_text(mapping.safety))
        if mapping.lighting:
            parts.append("- **Direct lights** — " + list_text(mapping.lighting))
        if mapping.shortcuts:
            parts.append("- **Shortcuts** — " + list_text(mapping.shortcuts))
        parts.append("")
    parts.extend([NOTES[short], ""])
    return parts


def render():
    i18n.set_language("en")
    grouped, class_count = inventory()
    trains = profiles.CATALOG
    countries = {region: [p for p in trains if p["region"] == region] for region in COUNTRIES}
    check(sum(map(len, countries.values())) == len(trains), "Unknown country")
    check(all(category(p) in TYPES for p in trains), "Unknown vehicle type")
    check({p["short"] for p in trains} == set(NOTES), "Review profile notes after a catalogue change")
    output = [
        "# RailDeck train guide", "",
        "[RailDeck](../README.md) · [Quick start](QUICKSTART.md) · [Control guide](#control-guide) · [Route index](#route-index) · [Live tests](TESTING.md)", "",
        f"**{len(trains)} train profiles** · **{class_count} cab classes** · **{len(countries)} countries**", "",
        "In **Demo**, choose **Trains → country → train**. Look for the bold deck name below each heading. "
        "In **Auto TSW**, sit in the driving seat and RailDeck selects the matching profile. "
        "Demo includes every profile. Live driving requires the corresponding Train Sim World 7 content.", "",
        "## Find a train", "",
        "| Country | Profiles | Browse by type |",
        "|---|---:|---|",
    ]
    for region, members in countries.items():
        name = COUNTRIES[region]
        kinds = [f"[{label}](#{region.lower()}-{slug(label)})"
                 for kind, label in TYPES.items() if any(category(p) == kind for p in members)]
        output.append(f"| [{name}](#{slug(name)}) | {len(members)} | {list_text(kinds)} |")
    output.extend([
        "",
        "**Training Center (TTC)** — " + list_text(link(p, p["short"]) for p in trains if p["tag"] == "TTC"),
        "",
        "Use the [route and content pack index](#route-index) if several trains have similar names. "
        "A cab class is a vehicle type RailDeck can recognise. A train with two different end cars can have "
        "two cab classes under one profile. **YN2** and **YN3b** distinguish the CSX versions that share a deck name.",
        "",
        "## Control guide", "",
        "| In this guide | What to expect in TSW |",
        "|---|---|",
        "| **Direct** | RailDeck has a mapping for that cab control through the TSW HTTP API. The active cab, writable controls and returned values determine what is available. |",
        "| **Direct lights** | Open **Lights** for these cab-specific controls. Some are momentary buttons. A switch position alone cannot tell you whether the lamp has power. |",
        "| **Shortcuts** | These buttons send TSW’s default game keys. Keep the game in the foreground. Reassigned keys and differences between cabs can change the result. |",
        "| **Combined power and brake** | Power and braking share one cab handle. On a TSC-X, release the brake and bring the power lever back to idle before taking power. |",
        "| **Safety** | The system name identifies the profile. A mapped switch or acknowledgement confirms only that individual command. Check the system indication in the cab. |",
        "",
        "The entries list the main driving controls and selected shortcuts. When a grey key on the bottom row "
        "shows **Keyboard**, press **+** or **−** marked **Key** or **Combined** to change power or braking "
        "one step at a time. The physical lever can then differ from the position in TSW. "
        "Some locomotives need the active end to be identified before the controls appear. "
        "The catalogue describes intended mappings. Live behaviour can vary by route, vehicle version and cab.",
        "",
        "### Common shortcuts", "",
        "RailDeck sends the physical key positions on a US QWERTY keyboard. Changing the display "
        "language leaves those positions unchanged. On QWERTZ or AZERTY, check the TSW bindings "
        "for the positions marked Y and U on QWERTY, and the two keys to the right of L "
        "(semicolon and apostrophe). Direct cab controls work independently of keyboard layout.", "",
        "| Function | TSW default keys |",
        "|---|---|",
        "| Increase / decrease power | " + code("A") + " / " + code("D") + " |",
        "| Apply / ease the train brake | " + code("apostrophe") + " / " + code("semicolon") + " for separate handles, " + code("D") + " / " + code("A") + " for combined handles |",
        "| Step the reverser | " + code("W") + " / " + code("S") + " |",
        "| Left / right passenger doors | " + code("Y") + " / " + code("U") + " where provided |",
        "| Headlights, cab light, gauges | " + code("H") + " / " + code("SHIFT+H") + ", " + code("L") + ", " + code("I") + " where no direct mapping is available |",
        "| Signaller | " + code("TAB") + " opens the interaction menu. The Koploper uses a dedicated cab contact. |",
        "| Emergency brake | Direct on the Koploper and on BR 143, BR 111 and 766 cabs that report a dedicated valve. Other profiles send " + code("BACKSPACE") + ". Check the result in TSW. [Using the red key](QUICKSTART.md#emergency-braking-in-tsw) |",
        "",
        "### US brakes", "",
        "For a shared power and dynamic brake handle, select **Idle** and check the cab. Open **Systems** "
        "and press **Dyn. brake +** for each step. On AC4400CW and Tri-Rail cab cars the first step is **Setup**. "
        "Use **Dyn. brake −** to back off one step, or **Dyn. off** to request idle. If the handle is between "
        "mapped positions, return it to idle in the cab. The separate train brake stays available.", "",
        "Where **Start-up** offers **Service**, **Suppression** and **Handle off**, the brake axis covers the ordinary service range. "
        "If the brake starts in Handle Off, select **Service** at a standstill and check the cab indication.", "",
        "On the NJT ALP-46, ALP-45DP and Multi-Level cab car, the brake lever selects a valve position. "
        "The positions on the axis are release, hold (labelled **Locked**), **Lap** and **Service**. Watch the pressure as the valve stays in position.",
        "",
    ])
    for region, members in countries.items():
        output.extend([f"## {COUNTRIES[region]}", "",
                       "[Find a train](#find-a-train) · [Route index](#route-index)", ""])
        for kind, label in TYPES.items():
            selected = [p for p in members if category(p) == kind]
            if not selected:
                continue
            output.extend([f'<a name="{region.lower()}-{slug(label)}"></a>', "", f"### {label}", ""])
            for p in sorted(selected, key=lambda p: title(p).casefold()):
                output.extend(render_train(p, grouped[p["name"]]))

    output.extend([
        "## Route index", "",
        "These are the route and pack labels in RailDeck’s catalogue. A listing identifies the mapped version. "
        "The services available to you depend on the content you own and the selected timetable.", "",
        "| Route or content pack | Train profiles |",
        "|---|---|",
    ])
    by_route = defaultdict(list)
    for p in trains:
        for route, _ in grouped[p["name"]]:
            by_route[route].append(p)
    for route in sorted(by_route, key=str.casefold):
        linked = list_text(link(p) for p in sorted(by_route[route], key=lambda p: title(p).casefold()))
        output.append(f"| {route} | {linked} |")
    output.extend(["", "[Back to the train finder](#find-a-train) · [Control guide](#control-guide)", ""])
    doc = "\n".join(output)
    validate(doc, trains)
    return doc


def code(key):
    return f"`{key}`"


def validate(doc, trains):
    explicit = re.findall(r'<a name="([^"]+)"></a>', doc)
    headings = re.findall(r"^## (.+)$", doc, re.M)
    headings.extend(re.findall(r"^### (US brakes|Common shortcuts)$", doc, re.M))
    counts = Counter(explicit + [slug(h) for h in headings])
    targets = set(re.findall(r"\]\(#([^)]+)\)", doc))
    check(all(n == 1 for n in counts.values()), "Duplicate navigation target")
    check(not (targets - counts.keys()), f"Broken internal links: {targets - counts.keys()}")
    check(all(train_id(p) in targets for p in trains), "A profile is absent from the route index")
    check(doc.count("\n#### ") == len(trains), "Duplicate or missing train section")
    check("RVM_" not in doc and "rijtuigen" not in doc, "Untranslated identifiers in guide")


def main():
    parser = argparse.ArgumentParser(description="Generate the RailDeck train guide.")
    parser.add_argument("--check", action="store_true", help="Check the guide without writing it.")
    args = parser.parse_args()
    doc = render()
    if args.check:
        if not OUTPUT.is_file() or OUTPUT.read_text(encoding="utf-8") != doc:
            parser.error("The train guide is out of date. Run tools/train_catalog.py to regenerate it.")
    else:
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        OUTPUT.write_text(doc, encoding="utf-8", newline="\n")
    print(f"{OUTPUT.name} · {len(profiles.CATALOG)} profiles · {len(profiles.BY_CLASS)} cab classes")


if __name__ == "__main__":
    main()
