"""Passive WinMM input for a TSC-X or a controller explicitly selected by name.

No background polling, input capture, configuration changes or output commands.
The host calls read regularly, including while the Stream Deck is disconnected.
"""
import ctypes as C
import math
import re
import threading
import time
from collections import Counter
from dataclasses import dataclass

try:
    import winreg
except ImportError:
    winreg = None


AXES = "XYZRUV"
_DEADBAND = .0015
_AUTO = re.compile(r"(?<![a-z0-9])(?:tsc[- _]?x|train[ _-]+simulator[ _-]+controller)(?![a-z0-9])", re.I)
_BRAND = re.compile(r"sim[ _-]?workshop(?: usb)?(?: (?:train )?controller)?", re.I)
_REG_BASE = r"SYSTEM\CurrentControlSet\Control"


def normalize(raw, start, end, deadzone=.02):
    """Scale either orientation. deadzone is the fraction trimmed at each end."""
    raw, start, end, deadzone = map(float, (raw, start, end, deadzone))
    if not all(map(math.isfinite, (raw, start, end, deadzone))) or start == end or not 0 <= deadzone < .5:
        raise ValueError("Ongeldige asbereik- of deadzonekalibratie")
    t = (raw - start) / (end - start)
    if t <= deadzone:
        return 0.
    if t >= 1. - deadzone:
        return 1.
    return (t - deadzone) / (1. - 2*deadzone)


def _automatic(name):
    return bool(_AUTO.search(name) or _BRAND.fullmatch(name.strip()))


class _Caps(C.Structure):
    """JOYCAPSW from joystickapi.h."""
    _fields_ = ([("mid", C.c_uint16), ("pid", C.c_uint16), ("product", C.c_wchar * 32)] +
                [(key, C.c_uint32) for key in
                 "Xmin Xmax Ymin Ymax Zmin Zmax buttons periodmin periodmax Rmin Rmax "
                 "Umin Umax Vmin Vmax flags maxaxes axes maxbuttons".split()] +
                [("regkey", C.c_wchar * 32), ("oem", C.c_wchar * 260)])


class _State(C.Structure):
    _fields_ = [(key, C.c_uint32) for key in
                "size flags X Y Z R U V buttons button_number pov reserved1 reserved2".split()]


def _reg_string(path, key):
    if winreg:
        for root in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
            try:
                with winreg.OpenKey(root, _REG_BASE + path, 0, winreg.KEY_READ) as entry:
                    value, kind = winreg.QueryValueEx(entry, key)
                    if kind == winreg.REG_SZ and value.strip():
                        return value.strip()
            except OSError:
                continue
    return ""


def _oem(slot, regkey):
    if not regkey or "\\" in regkey or "/" in regkey:
        return ""
    path = rf"\MediaResources\Joystick\{regkey}\CurrentJoystickSettings"
    # Registry slot numbers are one-based, WinMM numbers are zero-based.
    return _reg_string(path, f"Joystick{slot+1}OEMName")


def _name(oem, product):
    # WinMM often provides only "Microsoft PC-joystick driver".
    if oem and "\\" not in oem and "/" not in oem:
        full = _reg_string(rf"\MediaProperties\PrivateProperties\Joystick\OEM\{oem}", "OEMName")
        if full:
            return full
    return product.strip()


@dataclass(frozen=True)
class _Device:
    slot: int
    name: str
    signature: tuple
    ranges: tuple
    buttons: int


class _WinMM:
    def __init__(self):
        self.api = C.WinDLL("winmm")
        self.api.joyGetNumDevs.argtypes = []
        self.api.joyGetDevCapsW.argtypes = [C.c_size_t, C.POINTER(_Caps), C.c_uint]
        self.api.joyGetPosEx.argtypes = [C.c_uint, C.POINTER(_State)]
        for call in (self.api.joyGetNumDevs, self.api.joyGetDevCapsW, self.api.joyGetPosEx):
            call.restype = C.c_uint

    def _caps(self, slot):
        cap = _Caps()
        if self.api.joyGetDevCapsW(slot, C.byref(cap), C.sizeof(cap)):
            return None, None
        signature = (cap.mid, cap.pid, cap.product, cap.axes, cap.buttons, _oem(slot, cap.regkey))
        return cap, signature

    def list_devices(self):
        devices = []
        for slot in range(min(16, self.api.joyGetNumDevs())):
            cap, signature = self._caps(slot)
            if cap is None:
                continue
            name = _name(signature[-1], cap.product) or f"Joystick {slot+1}"
            # JOYCAPS_HASZ/HASR/HASU/HASV define actual axes, including gaps.
            axes = AXES[:min(2,cap.axes)] + "".join(a for i, a in enumerate("ZRUV") if cap.flags & (1 << i))
            ranges = tuple((axis, getattr(cap, axis+"min"), getattr(cap, axis+"max")) for axis in axes)
            devices.append(_Device(slot, name, signature, ranges, min(32, cap.buttons)))
        return devices

    def sample(self, device):
        # A slot can be reused between two polls. Recheck identity before
        # reading the selected controller so calibration cannot migrate.
        _, signature = self._caps(device.slot)
        if signature != device.signature:
            return None
        pos = _State()
        pos.size = C.sizeof(pos)
        pos.flags = 0x80 | sum(1 << AXES.index(axis) for axis, _, _ in device.ranges)
        if self.api.joyGetPosEx(device.slot, C.byref(pos)):
            return None
        axes = {axis: normalize(getattr(pos, axis), lo, hi, 0.)
                for axis, lo, hi in device.ranges if hi > lo}
        buttons = {i+1 for i in range(device.buttons) if pos.buttons & (1 << i)}
        return axes, buttons


class Reader:
    """An empty selection means automatic TSC-X detection, never 'first device'."""
    def __init__(self):
        self._lock = threading.Lock()
        self._selected = ""
        self._next_scan = 0.
        self._devices = {}
        self._active = None
        self._delivered = None
        self._previous = {}
        try:
            self._backend = _WinMM()
        except (AttributeError, OSError):
            self._backend = None

    def _scan(self):
        try:
            found = self._backend.list_devices() if self._backend else []
        except OSError:
            found = []
        counts = Counter(d.name.casefold() for d in found)
        self._devices = {(d.name if counts[d.name.casefold()] == 1 else f"{d.name} [{d.slot+1}]"): d
                         for d in found}
        if self._selected:
            active = self._devices.get(self._selected)
        else:
            choices = [d for d in found if _automatic(d.name)]
            active = choices[0] if len(choices) == 1 else None
        if active != self._active:
            self._previous.clear()
        self._active = active
        self._next_scan = time.monotonic() + (2. if active else .85)

    def devices(self) -> list[str]:
        """Enumerate names for manual selection. No button or axis sampling."""
        with self._lock:
            self._scan()
            return list(self._devices)

    def select(self, name) -> None:
        with self._lock:
            self._selected = str(name or "").strip()
            self._next_scan = 0.
            self._active = None
            self._previous.clear()

    def read(self) -> tuple[str, dict[str, float], set[int]] | None:
        """Return uncalibrated 0..1 axes and currently held one-based buttons."""
        with self._lock:
            if time.monotonic() >= self._next_scan:
                self._scan()
            if self._active is None:
                self._delivered = None
                return None
            # A rescan can move a controller to a different WinMM slot
            # without a failed poll in between. The displayed name alone
            # cannot tell the lever pickup logic to start over.
            if (self._delivered is not None and self._delivered != self._active
                    and self._delivered.name == self._active.name):
                self._delivered = None
                return None
            try:
                data = self._backend.sample(self._active)
            except OSError:
                data = None
            if data is None:
                self._active = None
                self._delivered = None
                self._previous.clear()
                self._next_scan = time.monotonic() + .35
                return None
            axes, buttons = data
            for key, value in axes.items():
                last = self._previous.get(key, value)
                if 0 < value < 1 and abs(value - last) < _DEADBAND:
                    axes[key] = last
            self._previous = axes.copy()
            self._delivered = self._active
            return self._selected or self._active.name, axes, buttons
