"""Offline tests using a synthetic WinMM device table and input reports."""
import unittest
from unittest.mock import patch

import tscx as t


class API:
    def __init__(self):
        self.names = {0: "USB Gamepad", 1: "Sim Workshop Yoke"}
        self.pressed = 0
        self.samples = []
        self.x = 1500

    def joyGetNumDevs(self):
        return 16

    def joyGetDevCapsW(self, slot, cap, length):
        if slot not in self.names:
            return 167
        c = cap._obj
        c.product = self.names[slot]
        c.axes, c.buttons, c.flags = 3, 32, 1
        c.Xmin, c.Xmax, c.Ymax, c.Zmax = 500, 2500, 65535, 1023
        return 0

    def joyGetPosEx(self, slot, state):
        self.samples.append(slot)
        p = state._obj
        assert p.size == 52 and p.flags == 0x87
        p.X, p.Y, p.Z, p.buttons = self.x, 65535, 0, self.pressed
        return 0


class ReaderTest(unittest.TestCase):
    def setUp(self):
        backend = t._WinMM.__new__(t._WinMM)
        backend.api = self.api = API()
        with patch.object(t, "_WinMM", return_value=backend):
            self.r = t.Reader()

    def test_normalize(self):
        for a,b in [(0,1), (1,0), (100,450), (.97,.08)]:
            self.assertEqual(t.normalize(a + (b-a)*.015, a, b), 0.)
            self.assertAlmostEqual(t.normalize((a+b)/2, a, b), .5)
            self.assertEqual(t.normalize(a + (b-a)*1.1, a, b), 1.)
        for args in ((1,1,1), (0,0,1,.5), (float("nan"), 0, 1)):
            self.assertRaises(ValueError, t.normalize, *args)

    def test_automatic(self):
        self.assertIsNone(self.r.read())
        self.assertEqual(self.r.devices(), ["USB Gamepad", "Sim Workshop Yoke"])
        self.assertFalse(self.api.samples)
        for name in ("Sim Workshop", "TSC-X", "TSCX Controller", "USB Train Simulator Controller"):
            self.api.names[5] = name
            self.r.devices()
            self.api.pressed = 1 | (1 << 10) | (1 << 31)
            self.assertEqual(self.r.read(), (name, {"X":.5, "Y":1., "Z":0.}, {1, 11, 32}))
        self.assertEqual(set(self.api.samples), {5})

    def test_explicit_and_unplug(self):
        self.r.select("USB Gamepad")
        self.assertEqual(self.r.read()[0], "USB Gamepad")
        self.api.names[0] = "Different device"
        self.assertIsNone(self.r.read())
        self.api.names[4] = "TSC-X"
        self.r.devices()
        self.assertIsNone(self.r.read())
        self.r.select("")
        self.assertEqual(self.r.read()[0], "TSC-X")
        self.assertEqual(self.api.samples, [0,4])

    def test_hotplug_hysteresis(self):
        with patch.object(t.time, "monotonic", return_value=10.) as clock:
            self.assertIsNone(self.r.read())
            self.api.names[3] = "TSC-X"
            clock.return_value += 1
            self.assertEqual(self.r.read()[1]["X"], .5)
            self.api.x += 1
            self.assertEqual(self.r.read()[1]["X"], .5)
            self.api.x += 7
            self.assertEqual(self.r.read()[1]["X"], .504)
            del self.api.names[3]
            self.assertIsNone(self.r.read())
            self.api.names[2] = "TSC-X"
            clock.return_value += 1
            self.assertEqual(self.r.read()[0], "TSC-X")
            self.assertEqual(self.api.samples[-1], 2)

    def test_identical_name_in_new_slot_requires_fresh_pickup(self):
        with patch.object(t.time, 'monotonic', return_value=10.) as clock:
            for name in ('', 'TSC-X'):
                with self.subTest(selection=name):
                    self.api.names = {3:'TSC-X'}
                    self.r.select(name)
                    self.api.x = 500
                    self.assertEqual(self.r.read()[1]['X'], 0.)
                    self.api.names = {5:'TSC-X'}
                    self.api.x = 2500
                    clock.return_value += 2.1
                    self.assertIsNone(self.r.read())
                    self.assertEqual(self.r.read()[1]['X'], 1.)
                    clock.return_value += 2.1
                    self.assertEqual(self.r.read()[1]['X'], 1.)
                    self.api.names.clear()
                    clock.return_value += 2.1
                    self.assertIsNone(self.r.read())

    def test_duplicate(self):
        self.api.names.update({2:"TSC-X", 3:"TSC-X"})
        self.assertIsNone(self.r.read())
        self.assertFalse(self.api.samples)
        self.r.select("TSC-X [4]")
        self.assertEqual(self.r.read()[0], "TSC-X [4]")
        self.assertEqual(self.api.samples, [3])

    def test_registry(self):
        with patch.object(t, "_reg_string", side_effect=["VID_0000&PID_0000", "TSC-X"]) as reg:
            oem = t._oem(2, "DINPUT.DLL")
            self.assertEqual(reg.call_args.args[1], "Joystick3OEMName")
            self.assertEqual(t._name(oem, "Windows joystick"), "TSC-X")


if __name__ == "__main__":
    unittest.main()
