"""Exercise the Tri-Rail start-up page without a simulator or input devices."""
from unittest import TestCase

from cab import SERVICE, axis_action, build
from demo import Demo
from desk import Desk
from profiles import CATALOG


TRAINS = [p for p in CATALOG if p['short'] in ('Rotem', 'Palm Cloud')]
SLOTS = {9: 'USCutIn', 10: 'USEngineRun', 11: 'USGenerator', 12: 'USControl', 13: 'USCabSetup'}


class RotemPractice(TestCase):
    def bench(self, p):
        desk = Desk()
        self.addCleanup(desk.close)
        desk.practice(p)
        desk.goto('opstart')
        return desk

    def click(self, desk, slot):
        desk.down(slot)
        desk.up(slot)

    def start(self, desk):
        self.assertEqual(desk.keys()[3].detail, 'Max. rem')
        self.assertFalse(desk.keys()[3].action)
        for _ in SERVICE[1:]:
            self.click(desk, 28)
        self.assertEqual(desk.d['TrainBrake'], SERVICE[-1])
        self.assertEqual(desk.keys()[3].label, 'Oefenen')
        self.click(desk, 3)
        self.assertEqual(desk.d['Reverser'], .5)
        self.assertTrue(desk.d['lock'])
        self.assertTrue(all(desk.d[n] == 0 for n in SLOTS.values()))

    def test_selecting_a_train_still_starts_ready(self):
        self.assertEqual(len(TRAINS), 2)
        for p in TRAINS:
            with self.subTest(train=p['short']):
                desk = self.bench(p)
                self.assertFalse(desk.d['lock'])
                self.assertEqual(desk.d['Reverser'], 1)
                self.click(desk, 25)
                desk.demo.tick(3)
                self.assertGreater(desk.d['speed'], 0)
                self.assertFalse(desk.keys()[3].action)
                self.assertIsNone(desk.ctrl)
                self.assertIsNone(desk.sim)

    def test_setup_to_departure_from_the_deck(self):
        for p in TRAINS:
            with self.subTest(train=p['short']):
                desk = self.bench(p)
                self.start(desk)
                keys = desk.keys()
                self.assertEqual(keys[8].action[:2], ('step', 'MasterKey'))
                for slot in (10, 11, 12):
                    self.assertFalse(keys[slot].action)
                    self.assertEqual(keys[slot].detail, 'Cabine klaar')
                for slot in (13, 12, 11, 10, 9):
                    key = desk.keys()[slot]
                    self.assertEqual(key.action, ('set', SLOTS[slot], 1))
                    self.click(desk, slot)
                    self.assertTrue(desk.keys()[slot].active)
                    self.assertEqual(desk.keys()[slot].detail, 'Aan')
                    self.assertFalse(desk.keys()[slot].action)
                    self.assertTrue(desk.d['lock'])
                self.click(desk, 23)
                self.assertEqual(desk.page, 'rijden')
                self.click(desk, 16)
                self.assertEqual(desk.d['Reverser'], 1)
                self.click(desk, 29)
                desk.demo.tick(4)
                self.click(desk, 25)
                desk.demo.tick(5)
                self.assertGreater(desk.d['speed'], 0)

    def test_cut_in_before_setup_and_selector_interlock(self):
        for p in TRAINS:
            with self.subTest(train=p['short']):
                desk = self.bench(p)
                self.start(desk)
                self.click(desk, 9)
                self.assertEqual(desk.d['USCutIn'], 1)
                for slot in (13, 12, 11, 10):
                    # An absolute selector, the virtual axes and the ordinary
                    # brake keys must all wait for the remaining contacts.
                    desk.switch('forward', True)
                    desk.switch('forward', False)
                    for role, fraction in (('brake', 0), ('power', 1)):
                        desk.execute(81, axis_action(p, desk.d, role, fraction))
                    self.click(desk, 27)
                    self.click(desk, 29)
                    desk.demo.press(90, ('key', 'W'))
                    desk.demo.tick(.5)
                    self.assertEqual(desk.d['Reverser'], .5)
                    self.assertEqual(desk.d['TrainBrake'], SERVICE[-1])
                    self.assertEqual(desk.d['Throttle'], 0.)
                    self.assertEqual(desk.d['speed'], 0.)
                    self.click(desk, slot)
                desk.switch('forward', True)
                desk.switch('forward', False)
                self.assertEqual(desk.d['Reverser'], 1)
                desk.execute(81, axis_action(p, desk.d, 'brake', 0))
                desk.demo.tick(4)
                desk.execute(80, axis_action(p, desk.d, 'power', .4))
                desk.demo.tick(4)
                self.assertGreater(desk.d['speed'], 0.)

    def test_missing_cut_in_and_ready_shortcut(self):
        for p in TRAINS:
            with self.subTest(train=p['short']):
                desk = self.bench(p)
                self.start(desk)
                for slot in (13, 10, 11, 12):
                    self.click(desk, slot)
                self.assertEqual(desk.demo.press(16, ('set', 'Reverser', 1)), 'Remkraan')
                self.assertEqual(desk.demo.press(29, ('brake_release',)), 'Remkraan')
                self.assertEqual(desk.d['Reverser'], .5)
                self.assertEqual(desk.d['TrainBrake'], SERVICE[-1])
                self.click(desk, 22)
                self.assertTrue(all(desk.d[n] == 1 for n in SLOTS.values()))
                self.assertFalse(desk.d['lock'])
                self.assertEqual(desk.d['Reverser'], 1)

    def test_stale_restart_and_contact_commands_are_inert(self):
        for p in TRAINS:
            with self.subTest(train=p['short']):
                desk = self.bench(p)
                self.start(desk)
                restart = desk.keys()[3].action
                self.click(desk, 13)
                old_pump = desk.keys()[12].action
                self.click(desk, 3)
                desk.demo.press(12, old_pump)
                self.assertEqual(desk.d['USControl'], 0)
                self.click(desk, 13)
                desk.demo.press(13, ('set', 'USCabSetup', 0))
                self.assertEqual(desk.d['USCabSetup'], 1)
                self.click(desk, 22)
                for name, value in (('speed', -.2), ('speed', .21), ('Throttle', .1),
                                    ('TrainBrake', 1.), ('TrainBrake', SERVICE[-2])):
                    desk.d.update(TrainBrake=SERVICE[-1], speed=0., Throttle=0.)
                    desk.d[name] = value
                    self.assertFalse(desk.keys()[3].action)
                    self.assertTrue(desk.demo.press(3, restart))
                    self.assertTrue(all(desk.d[n] == 1 for n in SLOTS.values()))

    def test_other_profiles_and_live_pages_have_no_practice_button(self):
        for p in CATALOG:
            with self.subTest(train=p['short']):
                if p not in TRAINS:
                    demo = Demo(p)
                    self.assertNotIn('USCabSetup', demo.snapshot)
                    self.assertNotEqual(build('opstart', p, demo.snapshot)[3].label, 'Oefenen')
                else:
                    d = {'speed': 0., 'TrainBrake': .45, 'Throttle': 0., 'Reverser': 0.}
                    self.assertNotEqual(build('opstart', p, d)[3].label, 'Oefenen')
