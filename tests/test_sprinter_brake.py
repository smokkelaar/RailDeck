"""Offline brake throws on Class 150 and 153 driving desks."""
from unittest import TestCase
from unittest.mock import Mock, call, patch

import cab
from controller import Control
from simulator import SimError
from tests.test_german_cabs import fixture


BRAKE = 'TrainBrake'
PRM = 'RVM_TFW_Class153_PRM_C'
DESKS = [(actor, side) for actor in (PRM, 'RVM_TFW_Class153_PRMLite_C') for side in 'LS']
DESKS += [(f'RVM_{operator}_Class150_{car}_C', 'F')
          for operator in ('TFW', 'GWR') for car in ('DMS', 'DMSL')]


class SprinterBrakeTests(TestCase):
    def setUp(self):
        self.enterContext(patch('controller.time.sleep'))
        self.enterContext(patch('controller.tap', side_effect=AssertionError('Unexpected key')))
        self.focus = self.enterContext(patch('controller.active_game', return_value=True))

    def throw(self, start, goal, feedback, actor=PRM, side='L', interrupt=None):
        sim, desk = fixture(actor, side, TrainBrake=start)
        ctrl = Control(sim, Mock())
        try:
            page = 'rijden' if goal == desk['_handles'][BRAKE][0] else 'standen'
            keys = cab.build(page, sim.profile, desk)
            index, action = next((i, k.action) for i, k in enumerate(keys)
                                 if k.action == ('set', BRAKE, goal))
            if interrupt:
                def stop(field):
                    self.assertEqual(field, BRAKE)
                    if not sim.set.called:return start
                    interrupt(sim, ctrl)
                    return .5
                sim.read.side_effect = stop
            else:
                # The first read checks for an emergency application before dispatch.
                sim.read.side_effect = [start,*feedback]
            ctrl.perform(index, action, desk['_id'])
            return sim, ctrl, index
        finally:
            ctrl.close()

    def test_only_the_requested_target_is_written(self):
        for actor, side in DESKS:
            for start, goal, feedback in (
                    (.75, 0., [.5, 0.]),   # Class 153 stopped at .5 on the first release.
                    (.75, 0., [.5, .25, 0.]),
                    (0., .75, [.25, .5, .75]),
                    (0., .75, [.75]),
                    (.75, .25, [.5, .25])):
                with self.subTest(actor=actor, side=side, feedback=feedback):
                    sim, ctrl, _ = self.throw(start, goal, feedback, actor, side)
                    self.assertEqual(sim.set.call_args_list, [call(BRAKE, goal)] * len(feedback))
                    self.assertEqual(sim.read.call_args_list, [call(BRAKE)] * (1+len(feedback)))
                    self.assertEqual(ctrl.targets[BRAKE][:2], (sim.identity, goal))
                    ctrl.notice.assert_not_called()

    def test_stalled_reversed_or_invalid_feedback_stops_the_throw(self):
        invalid = ([.75], [.5, .5], [.5, .75], [.508, .492], [.4], [1.], [None],
                   [False], [float('nan')], [KeyError(BRAKE)], [.5, SimError('Offline')])
        cases = [(.75, 0., feedback) for feedback in invalid]
        cases += [(0., .75, [.242, .258]), (0., .5, [.75]), (.75, .25, [0.])]
        for start, goal, feedback in cases:
            with self.subTest(start=start, goal=goal, feedback=feedback):
                sim, ctrl, index = self.throw(start, goal, feedback)
                self.assertEqual(sim.set.call_args_list, [call(BRAKE, goal)] * len(feedback))
                self.assertNotIn(BRAKE, ctrl.targets)
                ctrl.notice.assert_called_once_with(index, 'Controleer')

    def test_interruption_after_first_write_prevents_retry(self):
        def change_cab(sim, ctrl):
            sim.identity = sim.snapshot['_id'] = (43, PRM, 'vehicle', 'S')

        for cause, interrupt in (
                ('cab', change_cab),
                ('cancel', lambda sim, ctrl: setattr(ctrl, 'cancel_before', float('inf'))),
                ('stale', lambda sim, ctrl: setattr(sim.valid, 'return_value', False)),
                ('focus', lambda sim, ctrl: setattr(self.focus, 'return_value', False))):
            with self.subTest(cause=cause):
                self.focus.return_value = True
                sim, ctrl, _ = self.throw(.75, 0., None, interrupt=interrupt)
                sim.set.assert_called_once_with(BRAKE, 0.)
                self.assertNotIn(BRAKE, ctrl.targets)

    def test_other_train_keeps_single_write(self):
        sim, _, _ = self.throw(.8, .1, [.5], 'RVM_DLG_DB_BR146-2_C', 'F')
        sim.set.assert_called_once_with(BRAKE, .1)

    def test_intercity_braking_from_power_to_max_service(self):
        actor='RVM_RIV_GWR_Class802_09_L_DPTF_5Car_C'
        for readings,ok in (([0.,-.25,-.89,-.9],True),([-.89,-.9],True),
                            ([.25,0.,-.25,-.26,-.89,-.9],True),([-.89,-.89],False),
                            ([0.,-.25,0.],False),([-1.],False),([.5],False)):
            with self.subTest(readings=readings):
                sim,d=fixture(actor,'',CombinedHandle=.5)
                sim.read.side_effect=[.5,*readings]
                ctrl=Control(sim,Mock())
                try:
                    cmd=cab.build('standen',sim.profile,d)[23].action
                    self.assertEqual(cmd,('set','CombinedHandle',-.9))
                    ctrl.perform(23,cmd,d['_id'])
                    self.assertEqual(sim.set.call_args_list,[call('CombinedHandle',-.9)]*len(readings))
                    self.assertEqual('CombinedHandle' in ctrl.targets,ok)
                    self.assertEqual(ctrl.notice.called,not ok)
                finally:
                    ctrl.close()

    def test_fast_transition_uses_measured_power_before_coast(self):
        from profiles import CATALOG
        for p in CATALOG:
            if p['short'] not in ('802 ×5','802 ×9','SNG 3'):continue
            for measured,expected in ((1.,2),(0.,1)):
                with self.subTest(train=p['short'],measured=measured):
                    sim,d=fixture(p['aliases'][0],'F',CombinedHandle=0.)
                    sim.read.side_effect=[0.,measured,0.,-.9]
                    ctrl=Control(sim,Mock())
                    try:
                        ctrl.perform(80,('set','CombinedHandle',1.),d['_id'])
                        ctrl.perform(81,('set','CombinedHandle',-.9),d['_id'])
                        self.assertEqual(sim.set.call_args_list,
                            [call('CombinedHandle',1.)]+[call('CombinedHandle',-.9)]*expected)
                        self.assertEqual(ctrl.notice.called,expected==1)
                    finally:
                        ctrl.close()

    def test_fast_transition_cancelled_after_losing_focus(self):
        actor='RVM_RIV_GWR_Class802_09_L_DPTF_5Car_C'
        sim,d=fixture(actor,'',CombinedHandle=0.)
        def lose_focus(field):
            if not sim.set.called:return 0.
            self.focus.return_value=False
            return 1.
        sim.read.side_effect=lose_focus
        ctrl=Control(sim,Mock())
        try:
            ctrl.perform(80,('set','CombinedHandle',1.),d['_id'])
            ctrl.perform(81,('set','CombinedHandle',-.9),d['_id'])
            sim.set.assert_called_once_with('CombinedHandle',1.)
        finally:
            ctrl.close()

    def test_intercity_release_only_repeats_at_confirmed_detents(self):
        from profiles import CATALOG
        for p in CATALOG:
            if p['short'] not in ('802 ×5','802 ×9'):continue
            for actor in p['aliases']:
                for readings,ok in (([-.26,-.25,0.],True),([-.26,0.],True),([0.],True),
                                    ([-.26,-.26],False),([-.25,-.26],False),([-.9],False),
                                    ([-1.],False),([False],False),([.25],False)):
                    with self.subTest(actor=actor,readings=readings):
                        sim,d=fixture(actor,'',CombinedHandle=-.9)
                        sim.read.side_effect=[-.9,*readings]
                        ctrl=Control(sim,Mock())
                        try:
                            cmd=cab.build('rijden',p,d)[29].action
                            self.assertEqual(cmd,('set','CombinedHandle',0.))
                            ctrl.perform(29,cmd,d['_id'])
                            self.assertEqual(sim.set.call_args_list,[call('CombinedHandle',0.)]*len(readings))
                            self.assertEqual('CombinedHandle' in ctrl.targets,ok)
                            self.assertEqual(ctrl.notice.called,not ok)
                        finally:
                            ctrl.close()
