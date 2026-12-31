"""Tri-Rail cab activation through a memory-only TSW connection."""
from unittest import TestCase
from unittest.mock import Mock, patch

import cab
from controller import Control
from profiles import CATALOG
from protection import for_cab
from simulator import Sim
from tests.test_switch import FakeTSW


CABS = ('RVM_MPB_TR_RotemCars_CabCar_C', 'RVM_MPB_TR_RotemCars_PalmCloudCabCar_C')
ROLE = 'USCabSetup'
INDEX = 13
ENABLE = ('set', ROLE, 1)


class RotemSetup(TestCase):
    def setUp(self):
        self.enterContext(patch('controller.time.sleep'))
        self.focus = self.enterContext(patch('controller.active_game', return_value=True))
        self.enterContext(patch('controller.tap', side_effect=AssertionError('Unexpected shortcut')))
        self.enterContext(patch('simulator.key_path', return_value=Mock(read_text=lambda **kw: 'offline')))

    def bench(self, actor, readonly=False):
        api = FakeTSW()
        api.load(actor, 'offline')
        api.speed = 0.
        api.positions.update(CabSetup=0., Reverser=0., MasterController=0., AutomaticBrake=.45)
        if readonly:
            api.readonly.add('CabSetup')
        sim = Sim()
        sim._request = api
        self.addCleanup(sim.close)
        for _ in range(40):
            sim._poll()
            if sim.valid() and not sim.pending_checks and sim.slow_sample:
                sim._poll()
                break
        self.assertTrue(sim.valid())
        ctrl = Control(sim, Mock())
        self.addCleanup(ctrl.close)
        return api, sim, ctrl

    def key(self, sim):
        return cab.build('opstart', sim.profile, sim.snapshot)[INDEX]

    def test_exact_tri_rail_binding_only(self):
        for profile in CATALOG:
            for actor in profile['aliases']:
                with self.subTest(actor=actor):
                    binding = for_cab(actor, '').get(ROLE)
                    if actor in CABS:
                        self.assertEqual(binding, ('CabSetup', (0, 1)))
                    else:
                        self.assertIsNone(binding)

    def test_one_way_button_and_readback_at_the_same_position(self):
        for actor in CABS:
            with self.subTest(actor=actor):
                api, sim, ctrl = self.bench(actor)
                key = self.key(sim)
                self.assertEqual((key.action, key.active, key.detail), (ENABLE, False, 'Uit'))
                ctrl.perform(INDEX, key.action, sim.identity)
                self.assertEqual(api.patches, [('CabSetup', 1.)])
                # The contact can already be on while the deck still shows Off.
                ctrl.perform(INDEX, key.action, sim.identity)
                sim.changed(True)
                sim._poll()
                key = self.key(sim)
                self.assertEqual((key.action, key.active, key.detail), ((), True, 'Aan'))
                ctrl.perform(INDEX, ENABLE, sim.identity)
                ctrl.perform(INDEX, ('set', ROLE, 0), sim.identity)
                self.assertEqual(api.patches, [('CabSetup', 1.)])
                ctrl.notice.assert_not_called()

    def test_live_conditions_override_the_old_button(self):
        for actor in CABS:
            api, sim, ctrl = self.bench(actor)
            key = self.key(sim)
            self.assertEqual(key.action, ENABLE)
            # Change only the simulator. No poll updates the dashboard.
            for field, invalid in (
                    ('Reverser', (-1., 1., .5, False, None, float('nan'))),
                    ('MasterController', (.125, -.15, False, None, float('nan'))),
                    ('AutomaticBrake', (.4, .55, .9, 1., None, float('nan'))),
                    ('speed', (-.05, .05, None, float('nan'))),
                    ('CabSetup', (1., .5, None, float('nan')))):
                for value in invalid:
                    with self.subTest(actor=actor, field=field, value=value):
                        old = api.speed if field == 'speed' else api.positions[field]
                        if field == 'speed':
                            api.speed = value
                        else:
                            api.positions[field] = value
                        ctrl.perform(INDEX, key.action, sim.identity)
                        if field == 'speed':
                            api.speed = old
                        else:
                            api.positions[field] = old
                        self.assertFalse(api.patches)
            for field in ('Reverser', 'AutomaticBrake', 'MasterController', 'CabSetup'):
                old = api.positions.pop(field)
                ctrl.perform(INDEX, key.action, sim.identity)
                api.positions[field] = old
            self.assertFalse(api.patches)

    def test_acknowledged_write_without_feedback_does_not_light_the_key(self):
        for actor in CABS:
            with self.subTest(actor=actor):
                api, sim, ctrl = self.bench(actor)
                original = api.values
                api.values = lambda path: ({'InputValue': 0.} if path.endswith('/CabSetup.InputValue')
                                           else original(path))
                ctrl.perform(INDEX, self.key(sim).action, sim.identity)
                self.assertEqual(api.patches, [('CabSetup', 1.)])
                ctrl.notice.assert_called_once_with(INDEX, 'Controleer')
                sim.changed(True)
                sim._poll()
                self.assertFalse(self.key(sim).active)
                self.assertEqual(self.key(sim).detail, 'Uit')

    def test_rejects_forged_contact_action_and_stale_cab(self):
        for actor in CABS:
            with self.subTest(actor=actor):
                api, sim, ctrl = self.bench(actor)
                for action in (('set', ROLE, 0), ('set', ROLE, .5), ('step', ROLE, (0, 1), 1, True),
                               ('hold', ROLE, 1, 0), ('set', ROLE, 1, 0)):
                    ctrl.perform(INDEX, action, sim.identity)
                ctrl.perform(INDEX, ENABLE, ('other cab',))
                self.focus.return_value = False
                ctrl.perform(INDEX, ENABLE, sim.identity)
                self.focus.return_value = True
                for field, bad in (('_nodes', 'AutomaticBrakeCutOut'), ('_special', (1, 0))):
                    table = sim.snapshot[field]
                    old = table[ROLE]
                    table[ROLE] = bad
                    ctrl.perform(INDEX, ENABLE, sim.identity)
                    del table[ROLE]
                    ctrl.perform(INDEX, ENABLE, sim.identity)
                    table[ROLE] = old
                self.assertFalse(api.patches)
                self.assertFalse(ctrl.active)

    def test_readonly_and_unrelated_vehicles_reject_replayed_commands(self):
        for actor in CABS:
            with self.subTest(actor=actor):
                api, sim, ctrl = self.bench(actor, readonly=True)
                self.assertNotIn(ROLE, sim.confirmed)
                self.assertNotEqual(self.key(sim).action, ENABLE)
                ctrl.perform(INDEX, ENABLE, sim.identity)
                self.assertFalse(api.patches)
        # Another Rotem vehicle, the MBTA CTC-5, is not a Tri-Rail cab.
        api, sim, ctrl = self.bench('RVM_BOW_MBTA_DoubleDeckCars_CabCar_C')
        self.assertEqual(sim.profile['short'], 'CTC-5')
        sim.snapshot['_nodes'][ROLE] = 'CabSetup'
        sim.snapshot['_special'][ROLE] = (0, 1)
        sim.snapshot[ROLE] = 0
        ctrl.perform(INDEX, ENABLE, sim.identity)
        self.assertFalse(api.patches)
