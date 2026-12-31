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
    "Wipers": "Wiper WiperSpeed WiperSetting WiperSwitch WiperControl EngineerWiperSwitch WindowWiperControl "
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
_TFW = re.compile(r"^([LS])_(?:Reverser|TrainBrake|Throttle|Horn|Headlights|CabLights|"
                  r"AWSAcknowledge)_(?:IrregularLever|PushButton)$", re.I)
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
    # Class 153 distinguishes large and small cabs. A generic "_L" can
    # simply mean the left of the desk, so only accept these known forms.
    tfw = _TFW.fullmatch(name)
    if tfw:
        return _ROLES.get(base[2:].lower()), tfw[1].upper()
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


def _reported_cab(request, cancelled):
    for path in CAB_PATHS:
        if cancelled():
            return ""
        side = cab_from_values(_get(request, "get/" + path).get("Values"))
        if side:
            return side
    return ""


_CAB_LEVERS = ("Throttle", "TrainBrake", "Reverser", "CombinedHandle",
               "PowerHandle", "LocoBrake", "DynamicBrake")


def _driver_end(names):
    # DriverInput is scoped to the current desk. On the BR 146.2, both explicit
    # cab calls can fail while these controls all identify the selected end.
    # Never infer the seat from a single switch, an exterior light, or the
    # complete CurrentDrivableActor tree (which contains both ends).
    levers = []
    for name in names:
        role, side = _role(name)
        if side and role in _CAB_LEVERS:
            levers.append((_CAB_LEVERS.index(role), side, name))
    if len({key for key, _, _ in levers}) >= 2 and len({side for _, side, _ in levers}) == 1:
        _, side, node = min(levers)
        return side, node
    return "", ""


def driver_cab(request, cancelled=lambda: False, include_node=False):
    """Return F/B, TfW L/S, or ''. Optionally include a DriverInput check node."""
    names = () if cancelled() else _nodes(_get(request, "list/DriverInput"))
    result = _driver_end(names)
    return result if include_node else result[0]


def shunter_desk(request, actor, cancelled=lambda: False):
    """A shunter's left/right desk cannot be inferred from its front/back cab."""
    import german_cabs
    names = () if cancelled() else _nodes(_get(request, "list/DriverInput"))
    return german_cabs.shunter_desk(actor, names)


def get_active_cab(request, cancelled=lambda: False, include_node=False):
    """Direct cab reports have no DriverInput node and use an empty check name."""
    reported = _reported_cab(request, cancelled)
    if reported:
        return (reported, "") if include_node else reported
    return driver_cab(request, cancelled, include_node)


def _listed_name(entry, alternate):
    """TSW lists children as Name or NodeName. Don't accept conflicting names."""
    if not isinstance(entry, dict):
        return None
    name = entry.get("Name", entry.get(alternate))
    if isinstance(name, str) and entry.get(alternate, name) == name:
        return name
    return None


def _listed_writable(endpoints, prop):
    if not isinstance(endpoints, list):
        return False
    matches = [e for e in endpoints if _listed_name(e, "EndpointName") == prop]
    return len(matches) == 1 and matches[0].get("Writable") is True


def endpoint_writable(result, node, prop="InputValue"):
    """Validate metadata for one named child without making another request."""
    return (isinstance(result, dict) and result.get("Result", "Success") == "Success"
            and result.get("NodeName", node) == node
            and _listed_writable(result.get("Endpoints"), prop))


def writable(request, node, prop="InputValue"):
    """Check one exact child on demand, without writing or reading its value."""
    if prop not in ("InputValue", "Interacting") or not _role(node)[0]:
        return False
    result = _get(request, "list/" + ACTOR + "/" + quote(node, safe=""))
    return endpoint_writable(result, node, prop)


def _nodes(result):
    nodes = result.get("Nodes")
    if isinstance(nodes, list):
        for node in nodes:
            name = _listed_name(node, "NodeName")
            if not name:
                continue
            if "Endpoints" in node and not _listed_writable(node["Endpoints"], "InputValue"):
                continue
            yield name


def canonical_nodes(request, cancelled=lambda: False) -> dict[str, str]:
    """Index unambiguous actor children by casefolded name in one GET.

    TSW accepts a different case on input but returns its own spelling on
    reads. Keep that spelling for exact validation of replies and subscriptions.
    """
    if cancelled():
        return {}
    result = _get(request, "list/" + ACTOR)
    if cancelled() or result.get("NodeName", ACTOR) != ACTOR:
        return {}
    index = {}
    for name in _nodes(result):
        if _VALID.fullmatch(name):
            key = name.casefold()
            index[key] = name if key not in index else None
    return {key: name for key, name in index.items() if name is not None}


def discover(request, cancelled=lambda: False, cab=None, *, children=None):
    """Map unique roles in at most 5 GETs. Supply cab='' to skip cab lookup.

    Pass canonical_nodes() or its values as children to reuse an actor list.
    An unqualified actor control takes precedence over a side-specific copy.
    If multiple aliases remain, DriverInput can disambiguate but never create
    an actor child. A missing/ambiguous cab never picks one of two cab ends.
    """
    if cancelled():
        return {}
    if children is None:
        children = canonical_nodes(request, cancelled)
    if isinstance(children, dict):
        children = children.values()
    grouped, uncertain = {}, set()
    for name in children:
        role, side = _role(name)
        if role:
            grouped.setdefault(role, {}).setdefault(side, set()).add(name)
            if _SUFFIX.sub("", _PREFIX.sub("", name)).lower() in _COLLISIONS:
                uncertain.add(name)
    if cancelled() or not grouped:
        return {}
    sides = {side for group in grouped.values() for side in group if side}
    drivers = None
    if cab is None and sides:
        cab = _reported_cab(request, cancelled)
        if not cab and not cancelled():
            drivers = set(_nodes(_get(request, "list/DriverInput")))
            cab, _ = _driver_end(drivers)
    if cancelled():
        return {}
    # A single F-only or B-only set is common on single-ended power cars.
    active = cab if cab in ("F", "B", "L", "S") else next(iter(sides)) if len(sides) == 1 else ""
    assigned = {}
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
