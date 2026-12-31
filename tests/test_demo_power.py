"""A shared practice handle must stay at idle after a brake release."""
import unittest

from desk import Desk
from profiles import CATALOG


class DemoPower(unittest.TestCase):
    def setUp(self):
        self.desk = Desk()
        self.addCleanup(self.desk.close)
        self.now = 0.

    def combined(self):
        for p in CATALOG:
            if p['combined']:
                with self.subTest(train=p['short']):
                    self.desk.practice(p)
                    yield self.desk

    def sample(self, power, brake):
        self.now += .08
        axes = {'power': ['X', 0, 1], 'brake': ['Y', 0, 1]}
        state = ('mock', {'X': power, 'Y': brake}, set())
        self.desk.panel.sample(state, {'enabled': True, 'axes': axes}, self.now)

    def test_physical_levers_require_idle_after_release(self):
        for desk in self.combined():
            self.sample(0, 0)
            self.sample(.8, 0)
            desk.demo.tick(3)
            self.assertGreater(desk.d['speed'], 0)
            self.sample(.8, 1)
            desk.demo.tick(5)
            self.assertEqual(desk.d['speed'], 0)
            self.sample(.8, 0)
            desk.demo.tick(5)
            # Sweeping through the usual pickup tolerance is not idle.
            for power in (.8, .06, .8, 0):
                self.sample(power, 0)
                self.assertEqual(desk.d['Throttle'], 0)
                self.assertEqual(desk.d['speed'], 0)
            self.sample(.8, 0)
            self.assertGreater(desk.d['Throttle'], 0)

    def test_virtual_brake_cancels_power(self):
        for desk in self.combined():
            desk.axis('power', 1)
            self.assertGreater(desk.d['Throttle'], 0)
            desk.axis('brake', 1)
            self.assertEqual(desk.d['Throttle'], 0)
            desk.axis('brake', 0)
            desk.demo.tick(3)
            self.assertEqual(desk.d['speed'], 0)
            desk.axis('power', 1)
            self.assertGreater(desk.d['Throttle'], 0)

    def test_xl_held_power_needs_a_new_press(self):
        for desk in self.combined():
            desk.down(25)
            self.assertGreater(desk.d['Throttle'], 0)
            for button in (28, 29):
                desk.down(button)
                desk.up(button)
            self.assertEqual(desk.d['TrainBrake'], 0)
            desk.repeat_keys(desk.held[25][1] + 1.)
            self.assertEqual(desk.d['Throttle'], 0)
            desk.up(25)
            desk.down(25)
            desk.up(25)
            self.assertGreater(desk.d['Throttle'], 0)

    def test_xl_brake_also_disarms_physical_power(self):
        for desk in self.combined():
            self.sample(0, 0)
            self.sample(.8, 0)
            desk.down(28)
            desk.up(28)
            self.sample(.8, 0)
            desk.down(29)
            desk.up(29)
            self.sample(.9, 0)
            self.assertEqual(desk.d['Throttle'], 0)

    def test_separate_handles_keep_their_own_position(self):
        desk = self.desk
        desk.axis('power', 1)
        desk.axis('brake', 1)
        self.assertEqual(desk.d['Throttle'], 1)
        self.assertTrue(desk.d['lock'])
