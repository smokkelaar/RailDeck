"""Read-only, bounded control discovery for TSW's current drivable vehicle.

The result contains actual child names, not quoted URL fragments or commands.
It is a map of candidates, not a conclusion about notch spacing, polarity,
whether a button is momentary, or whether the game permits a particular write.
Call writable on first use and invalidate both caches on a vehicle/cab change.
"""
import re
from urllib.parse import quote


ACTOR = "CurrentDrivableActor"
CAB_PATHS = (ACTOR + ".Function.IS_GetActiveCab", ACTOR + ".Function.GetActiveCab")

# Explicit whole names only. Display components, cutouts, emergency switches,
# secondary drivers' controls and 'up'/'down' buttons are not interchangeable
# with a normal switch. In particular MasterSwitch can be the reverser.
_ALIASES = {
    "Throttle": "ThrottleLever",
    "CombinedHandle": "CombinedPowerBrake CombinedThrottleBrake ThrottleAndBrake "
                      "ThrottleAndBrakeHandle PowerBrakeController TractionBrakeController "
                      "PowerBrakeHandle MasterController",
    "PowerHandle": "PowerController",
    "Regulator": "",
    "SteamBrake": "",
    "VacuumBrake": "",
    "Whistle": "WhistleLever",
    # TrainBrakeHandle is also the removable brake key on several vehicles.
    "TrainBrake": "AutomaticBrake AutomaticBrakeLever AutoBrake DriversBrake AutomaticBrake26C",
    "LocoBrake": "IndependentBrake IndependentBrakeLever DirectBrake",
    "DynamicBrake": "DynamicBrakeLever",
    "HandbrakeController": "Handbrake",
    "Reverser": "ReverserLever DirectionSelectorSwitch",
    "MasterKey": "MasterKeySwitch",
    "BrakeKey": "",
    "MainModeSelector": "",
    "CabLight": "CabLights CabLighting CabLightSwitch CabLightsSwitch CabLightsDesk "
                "CabLightSwitchDesk CenterCabLightSwitch CabinLights CabLightsPB CentralCabLight MainCabLight",
    "CabLightDoor": "",
    "TrainLights": "TrainLighting CoachLighting CoachLights PassengerLights "
                   "PassengerLighting PassengerSaloonLights SaloonLights SaloonLighting TrainLightSwitch",
    "GaugeLights": "GaugeLight GageLights GaugeLightSwitch ConsoleLights",
    "InstrumentLights": "InstrumentLight InstrumentLightSwitch InstrumentLightsSwitch DeskIlluminationSwitch",
    "GaugeLightDimmer": "GaugeLightsDimmer GaugeDimmer InstrumentLightDimmer ConsoleLightsDimmer "
                        "InstrumentLightsDimmer GuageLightDimmer",
    "IndicatorBrightness": "",
    "DeskLight": "DeskLights DeskLightSwitch",
    "Headlights": "Headlight HeadlightSwitch HeadlightsSwitch FrontHeadlight FrontHeadlights "
                  "FrontHeadlightsSwitch HeadlightsFront HeadlightsProxy HeadlightControl",
    "RearHeadlights": "HeadlightsBack RearHeadlight RearHeadlightsSwitch HeadlightsRear",
    "TailLights": "TailLight TailLightSwitch TailLightsSwitch",
    "HeadLightCenter": "HeadLightCentre",
    "HeadLightLeft": "",
    "HeadLightRight": "",
    "HeadlightsDimmer": "HeadlightDimmer",
    "MarkerLights": "FrontMarkerLightsSwitch",
    "DitchLights": "DitchLight DitchLightSwitch",
    "StepLights": "StepLightsSwitch",
    "Wipers": "Wiper WiperSetting WiperSwitch WiperControl EngineerWiperSwitch WindowWiperControl "
              "WindshieldWiperControl WindscreenWiper WindscreenWiperSpeed WiperControlOperatorSide",
    "WiperIntervalTime": "WiperIntervalSpeed",
    "Horn": "HornSwitch EngineersHorn WarningHorn",
    "HighHorn": "HornHigh",
    "LowHorn": "HornLow",
    "Bell": "BellSwitch",
    "DoorBuzzer": "",
    "GuardBuzzer": "ComBuzzerSwitch",
    "Pantograph": "PantographControl PantographStateSwitch PantographSwitch",
    "PantographSelector": "PantographSelectionSwitch",
    "PantographCompressor": "",
    "MCB": "CircuitBreaker MainCircuitBreaker",
    "Compressor": "AirCompressor CompressorSwitch",
    "TrainHeating": "",
    "TrainVoltageSupply": "",
    "EPBrakeSwitch": "",
    "Sander": "Sand SandSwitch SanderSwitch Sanding",
    "PZBAck": "PZBAcknowledge PZBAcknowledgeSwitch PZBWachsam",
    "PZBRelease": "PZBReleaseSwitch PZBFrei",
    "PZBOverride": "PZBOverrideSwitch PZBBefehl",
    "Sifa": "SifaPedal SifaButton",
    "AWS": "AWSReset AWSButton AWSAcknowledge AWSAcknowledgement",
    "DSD": "DSDPedal",
    "Alerter": "AlerterReset ResetAlerterButton",
    "ATBFuse": "",
    "DeadManFuse": "",
    "ATBAcknowledge": "",
    "ATBRelease": "",
    "ContactSignaller": "ContactDispatcherButton",
    "BlindFront": "",
    "BlindLeft": "",
    "BlindRight": "",
    "BlindTop": "",
}

_ROLES = {name.lower(): role for role, aliases in _ALIASES.items()
          for name in (role, *aliases.split())}
_VALID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_ ()-]{0,119}")
_TYPE = re.compile(r"(?: *\((?:(?:simple|irregular) *lever|lever|(?:push|toggle) *button)\)"
                   r"|_(?:SimpleLever|IrregularLever|PushButton|ToggleButton))$", re.I)
_PREFIX = re.compile(r"^([FB])_", re.I)
_SUFFIX = re.compile(r"_([FB])$", re.I)
_ATTACHED = re.compile(r"(?<=[a-z])([FB])$")
# Exact names may also designate the simulation or sound component. Look
# for these in DriverInput before considering them, even if they are unique.
_COLLISIONS = {"horn", "alerter", "dsd", "aws", "sifa", "pantograph"}


def _role(name):
    if not isinstance(name, str) or not _VALID.fullmatch(name):
        return None, ""
    base = _TYPE.sub("", name)
    side = ""
    for pattern in (_PREFIX, _SUFFIX, _ATTACHED):
        marker = pattern.search(base)
        if marker:
            side = marker[1].upper()
            base = pattern.sub("", base)
            break
    return _ROLES.get(re.sub(r"[ _-]", "", base).lower()), side


def _get(request, route):
    try:
        result = request(route, verb="GET", timeout=.45)
    except Exception:
        # Optional endpoints and even the entire actor disappear on cab exit.
        return {}
    if not isinstance(result, dict) or result.get("Result", "Success") != "Success":
        return {}
    return result


def cab_from_values(values):
    """Decode a subscription entry's Values into 'F', 'B', or '' (unknown)."""
    if isinstance(values, dict):
        front, back = values.get("bFront"), values.get("bBack")
        if front is True and back is False:
            return "F"
        if back is True and front is False:
            return "B"
    return ""


def get_active_cab(request, cancelled=lambda: False):
    for path in CAB_PATHS:
        if cancelled():
            return ""
        side = cab_from_values(_get(request, "get/" + path).get("Values"))
        if side:
            return side
    return ""


def _listed_writable(endpoints, prop):
    if not isinstance(endpoints, list):
        return False
    matches = [e for e in endpoints if isinstance(e, dict) and e.get("Name") == prop]
    return len(matches) == 1 and matches[0].get("Writable") is True


def writable(request, node, prop="InputValue"):
    """Check one exact child on demand, without writing or reading its value."""
    if prop not in ("InputValue", "Interacting") or not _role(node)[0]:
        return False
    result = _get(request, "list/" + ACTOR + "/" + quote(node, safe=""))
    if result.get("NodeName", node) != node:
        return False
    return _listed_writable(result.get("Endpoints"), prop)


def _nodes(result):
    nodes = result.get("Nodes")
    if isinstance(nodes, list):
        for node in nodes:
            if isinstance(node, dict) and isinstance(node.get("Name"), str):
                if "Endpoints" in node and not _listed_writable(node["Endpoints"], "InputValue"):
                    continue
                yield node["Name"]


def discover(request, cancelled=lambda: False, cab=None):
    """Map unique roles in 1–5 GETs. Supply cab='' to skip automatic cab lookup.

    An unqualified actor control takes precedence over a side-specific copy.
    If multiple aliases remain, DriverInput can disambiguate but never create
    an actor child. A missing/ambiguous cab never picks one of two cab ends.
    """
    if cancelled():
        return {}
    grouped, uncertain = {}, set()
    for name in _nodes(_get(request, "list/" + ACTOR)):
        role, side = _role(name)
        if role:
            grouped.setdefault(role, {}).setdefault(side, set()).add(name)
            if _SUFFIX.sub("", _PREFIX.sub("", name)).lower() in _COLLISIONS:
                uncertain.add(name)
    if cancelled() or not grouped:
        return {}
    sides = {side for group in grouped.values() for side in group if side}
    if cab is None and sides:
        cab = get_active_cab(request, cancelled)
    if cancelled():
        return {}
    # A single F-only or B-only set is common on single-ended power cars.
    active = cab if cab in ("F", "B") else next(iter(sides)) if len(sides) == 1 else ""
    assigned = {}
    drivers = None
    for role, group in grouped.items():
        common, sided = group.get("", set()), group.get(active, set())
        options = common | sided
        if len(options) > 1 or options & uncertain:
            if drivers is None:
                if cancelled():
                    return {}
                drivers = set(_nodes(_get(request, "list/DriverInput")))
            options = (options & drivers) or (options - uncertain)
        options = (common & options) or options
        if len(options) == 1:
            choice = next(iter(options))
            if role == "MasterKey":
                if cancelled():
                    return {}
                path = "get/" + ACTOR + "/" + quote(choice, safe="") + ".Property.InputIdentifier"
                values = _get(request, path).get("Values")
                if not isinstance(values, dict) or values.get("identifier") not in ("MasterSwitch", "MasterKeyToggle", "MasterKey"):
                    continue
            assigned[role] = choice
    return {} if cancelled() else assigned
