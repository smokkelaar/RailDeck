"""Brake limits on the German cabs and both Class 323 ends. Offline only."""
from unittest import TestCase
from unittest.mock import Mock, patch

import cab
from controller import Control
from simulator import Sim, SimError
from tests.test_german_cabs import fixture
from tests.test_switch import FakeTSW


TRAIN = 'TrainBrake'
COMBINED = 'CombinedHandle'
BR111 = 'RVM_MKN_DB_BR111_C'
DESKS = [(actor, side, TRAIN, 1., .8)
         for actor in (BR111, 'RVM_TTC_BR146_C') for side in ('F', 'B')]
DESKS += [('RVM_TTC_Doppelstock_766pbzfa_C', '', TRAIN, 1., .8)]
DESKS += [(f'RVM_TTC_Class323_DMS_{end}_C', '', COMBINED, -1., -.6)
          for end in ('A', 'B')]


class BrakeLimits(TestCase):
    def setUp(self):
        self.enterContext(patch('controller.time.sleep'))
        self.enterContext(patch('controller.active_game', return_value=True))
        self.enterContext(patch('controller.tap', side_effect=AssertionError('Unexpected key')))

    def test_only_brake_decrease_leaves_emergency_at_full_service(self):
        for actor, side, field, emergency, full in DESKS:
            with self.subTest(actor=actor, side=side):
                sim, d = fixture(actor, side, **{field: emergency})
                strip = cab.build('rijden', sim.profile, d)
                for key in strip[27:30]:
                    self.assertEqual(key.detail, 'Noodrem')
                self.assertEqual(strip[27].action[0], 'brake_reset')
                self.assertFalse(strip[28].action)
                self.assertFalse(strip[29].action)
                ctrl = Control(sim, Mock())
                try:
                    sim.set.side_effect = d.__setitem__
                    ctrl.perform(27, strip[27].action, d['_id'])
                    sim.set.assert_called_once_with(field, full)
                    self.assertEqual(d[field], full)
                    # The next frame may arrive before a second press of the old key.
                    ctrl.perform(27, strip[27].action, d['_id'])
                    sim.set.assert_called_once_with(field, full)
                finally:
                    ctrl.close()

    def test_no_service_detent_or_axis_overrides_emergency(self):
        for actor, side, field, emergency, full in DESKS:
            with self.subTest(actor=actor, side=side):
                sim, d = fixture(actor, side, **{field: emergency})
                keys = cab.build('standen', sim.profile, d)
                self.assertFalse(any(k.action or k.active for k in keys[16:24]))
                if field == COMBINED:
                    self.assertFalse(any(k.action or k.active for k in keys[8:16]))
                if 'BrakeCutIn' in d:
                    self.assertFalse(cab.build('opstart', sim.profile, d)[17].action)
                for fraction in (0., .5, 1.):
                    self.assertFalse(cab.axis_action(sim.profile, d, 'brake', fraction))
                    if field == COMBINED:
                        self.assertFalse(cab.axis_action(sim.profile, d, 'power', fraction))
                # Normal operation must return after a real handle movement.
                d[field] = full
                keys = cab.build('rijden', sim.profile, d)
                self.assertEqual(keys[29].action, ('set', field, 0. if field == COMBINED else .1))
                self.assertEqual(cab.axis_action(sim.profile, d, 'brake', 1.), ('set', field, full))

    def test_queued_steps_and_absolute_targets_recheck_the_live_lever(self):
        for actor, side, field, emergency, full in DESKS:
            # The dashboard still shows a normal intermediate braking step.
            initial = -.2 if field == COMBINED else .3 if actor == BR111 else .35
            sim, d = fixture(actor, side, **{field: initial})
            keys = cab.build('rijden', sim.profile, d)
            axis = cab.axis_action(sim.profile, d, 'brake', 1.)
            for index, action in ((28, keys[28].action), (29, keys[29].action), (90, axis)):
                with self.subTest(actor=actor, side=side, index=index):
                    self.assertTrue(action)
                    ctrl = Control(sim, Mock())
                    try:
                        sim.read.side_effect = lambda name: emergency if name == field else d[name]
                        sim.set.reset_mock()
                        ctrl.perform(index, action, d['_id'])
                        sim.set.assert_not_called()
                    finally:
                        ctrl.close()

    def test_timeout_does_not_repeat_release_into_a_new_emergency(self):
        for actor, side, field, emergency, full in DESKS:
            with self.subTest(actor=actor, side=side):
                sim, d = fixture(actor, side, **{field: full})
                sim.fast = (field,)
                sim.options.return_value = d['_handles'][field]
                sim.request.side_effect = [SimError('TimeoutError'), {}]
                actual = {field: emergency, 'class': actor, 'vehicle': d['_id'][2]}
                sim.read.side_effect = lambda name, *args: actual[name]
                with self.assertRaises(SimError):
                    Sim.set(sim, field, 0. if field == COMBINED else .1)
                sim.request.assert_called_once()

    def test_111_running_does_not_confirm_a_still_applied_brake(self):
        for side in ('F', 'B'):
            for demand in (.2, .8):
                with self.subTest(side=side, demand=demand):
                    sim, d = fixture(BR111, side, TrainBrake=.1, ValveDemand=demand)
                    strip = cab.build('rijden', sim.profile, d)
                    self.assertEqual(strip[29].detail, 'Geblokkeerd')
                    self.assertFalse(any(k.active for k in strip[27:30]))
                    self.assertFalse(any(k.active for k in cab.build('standen', sim.profile, d)[16:24]))
                    d['ValveDemand'] = 0.
                    self.assertTrue(cab.build('rijden', sim.profile, d)[29].active)
                    self.assertTrue(cab.build('standen', sim.profile, d)[16].active)

    def test_111_valve_demand_reaches_live_snapshot(self):
        api = FakeTSW()
        api.load(BR111, 'offline', 'F')
        api.positions.update(TrainBrake_F=.1, Reverser_F=.66, ReverserKey_F=1., Throttle_F=0.)
        valve = 'CurrentDrivableActor/Simulation/ForceRunDown_1.TrainBrake'
        original = api.values
        demand = .2
        api.values = lambda path: {'TrainBrake': demand} if path == valve else original(path)
        with patch('simulator.key_path', return_value=Mock(read_text=lambda **kw: '')):
            sim = Sim()
        sim._request = api
        self.addCleanup(sim.close)
        for _ in range(40):
            sim._poll()
            if sim.valid() and not sim.pending_checks and sim.slow_sample:
                sim._poll()
                break
        self.assertAlmostEqual(sim.snapshot['TrainBrake'], .1)
        self.assertAlmostEqual(sim.snapshot['ValveDemand'], .2)
        demand = 0.
        # A normal brake command refreshes the fast group only.
        sim.changed()
        sim._poll()
        self.assertEqual(sim.snapshot['ValveDemand'], 0.)
        self.assertFalse(api.patches)
