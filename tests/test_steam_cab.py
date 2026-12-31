"""Offline tests for the Stanier 8F auxiliary pages."""
from unittest import TestCase
from unittest.mock import Mock, call, patch

import cab
import protection
import steam_cab as steam
from controller import Control
from tests.test_german_cabs import fixture


ACTOR = 'RVM_TTC_8F_Engine_C'
PAGES = {
    'opstart': ('SteamEjector_Small', 'SteamEjector_Large', 'Damper_F', 'Damper_B'),
    'techniek': ('SteamInjector_Live', 'SteamInjector_Exhaust',
                 'WaterInjector_Live', 'WaterInjector_Exhaust'),
}


def desk():
    controls = steam.for_cab(ACTOR, '')
    return {'_id': (3, ACTOR, 'vehicle', ''), 'class': ACTOR, '_profile': {'short': '8F TTC'},
            '_nodes': {r: v[0] for r, v in controls.items()},
            '_special': {r: v[1] for r, v in controls.items()},
            **{r: 0. if len(v[1]) == 2 else .5 for r, v in controls.items()}}


class SteamCab(TestCase):
    def test_practice_uses_the_same_positions_without_live_cab_data(self):
        from demo import Demo
        from profiles import identify
        p=identify(ACTOR)
        local=Demo(p)
        d=local.snapshot
        seen=set()
        for page in PAGES:
            for i,key in enumerate(cab.build(page,p,d)[8:20],8):
                if not key.action:continue
                op,role,value=key.action
                if role in seen:continue
                seen.add(role)
                self.assertEqual(op,'set')
                self.assertFalse(steam.valid_position(d,role,value,0))
                local.press(i,key.action)
                self.assertEqual(d[role],value)
        self.assertEqual(seen,steam.ROLES)
        local.press(22,('setup',))
        self.assertFalse(any(d[n] for n in seen))

    def test_controller_only_moves_the_valve_shown_on_the_current_screen(self):
        self.enterContext(patch('controller.time.sleep'))
        focus=self.enterContext(patch('controller.active_game',return_value=True))
        self.enterContext(patch('controller.tap',side_effect=AssertionError('unexpected key')))
        sim,d=fixture(ACTOR,'')
        for role,(node,levels) in protection.for_cab(ACTOR,'').items():
            d['_nodes'][role]=node
            d['_special'][role]=levels
            d[role]=levels[0]
            sim.confirmed.add(role)
        ctrl=Control(sim,Mock())
        self.addCleanup(ctrl.close)
        sim.set.side_effect=lambda n,v:d.update({n:v})
        seen=set()
        for page in PAGES:
            for i,key in enumerate(cab.build(page,sim.profile,d)[8:20],8):
                if not key.action:continue
                op,role,value=key.action
                if role in seen:continue
                seen.add(role)
                self.assertEqual(op,'set')
                sim.set.reset_mock()
                sim.read.side_effect=lambda n:.5
                ctrl.perform(i,key.action,d['_id'])
                sim.read.side_effect=lambda n:d[n]
                focus.return_value=False
                ctrl.perform(i,key.action,d['_id'])
                sim.set.assert_not_called()
                focus.return_value=True
                ctrl.perform(i,key.action,d['_id'])
                ctrl.perform(i,key.action,d['_id'])
                self.assertEqual(sim.set.call_args_list,[call(role,value)])
        self.assertEqual(seen,steam.ROLES)

    def test_exact_nodes_and_two_pages(self):
        controls = steam.for_cab(ACTOR, '')
        self.assertEqual(set(controls), {'CylinderCocks', 'FireboxDoor', 'Blower',
                                        *PAGES['opstart'], *PAGES['techniek']})
        self.assertEqual(steam.ROLES, set(controls))
        self.assertTrue(all(node == role for role, (node, _) in controls.items()))
        self.assertFalse(steam.for_cab(ACTOR, 'R'))
        self.assertFalse(steam.for_cab('RVM_OTHER_8F_Engine_C', 'F'))
        self.assertFalse(any(k.action for k in steam.keys('rijden', desk())))
        for page, pairs in PAGES.items():
            keys = steam.keys(page, desk())
            self.assertEqual(len(keys), 12)
            self.assertEqual([k.action[1] for k in keys], ['CylinderCocks', 'FireboxDoor'] +
                             [role for role in ('Blower', *pairs) for _ in range(2)])
            for key in keys:
                self.assertEqual(key.action[0], 'set')
                self.assertIn(key.detail, ('0%', '50%'))

    def test_one_step_and_no_wrap_at_either_limit(self):
        d = desk()
        for page in PAGES:
            for role, levels in d['_special'].items():
                if role not in PAGES[page] + ('Blower', 'FireboxDoor', 'CylinderCocks'):
                    continue
                for i, current in enumerate(levels):
                    d[role] = current
                    goals = {levels[j] for j in (i-1, i+1) if 0 <= j < len(levels)}
                    buttons = steam.keys(page, d)
                    self.assertEqual({k.action[2] for k in buttons if k.action[:2] == ('set', role)}, goals)
                    for target in levels:
                        self.assertEqual(steam.valid_position(d, role, target, current), target in goals)

    def test_manual_position_and_stale_feedback(self):
        d = dict(desk(), Blower=.427, Damper_F=.427, CylinderCocks=.3, FireboxDoor=.7)
        keys = steam.keys('opstart', d)
        self.assertEqual([k.action for k in keys[2:4]], [('set', 'Blower', .4), ('set', 'Blower', .5)])
        self.assertFalse(any(keys[i].action for i in (0, 8, 9)))
        # The automatic fireman can stop the firebox door halfway.
        self.assertEqual(keys[1].action, ('set', 'FireboxDoor', 0.))
        self.assertEqual(steam.keys('opstart', dict(d, FireboxDoor=.3))[1].action, ('set', 'FireboxDoor', 1.))
        self.assertTrue(steam.valid_position(d, 'FireboxDoor', 0., .7))
        self.assertFalse(steam.valid_position(d, 'FireboxDoor', 0., .3))
        self.assertTrue(steam.valid_position(d, 'Blower', .5, .4270001))
        for changed in (.2, .4, .5, None, False, float('nan'), float('inf')):
            self.assertFalse(steam.valid_position(d, 'Blower', .5, changed))
        for goal in (True, None, .45, -.1, 1.1, float('nan')):
            self.assertFalse(steam.valid_position(d, 'Blower', goal, .427))

    def test_blower_accepts_the_node_name_listed_by_tsw(self):
        d = desk()
        d['_nodes'] = {**d['_nodes'], 'Blower': 'bLower'}
        self.assertTrue(any(k.action[:2] == ('set', 'Blower') for k in steam.keys('opstart', d)))
        self.assertTrue(steam.valid_position(dict(d, Blower=.5), 'Blower', .6, .5))

    def test_missing_or_unconfirmed_control_cannot_request_a_write(self):
        for invalid in ({'demo': True}, {'class': 'other'}, {'_id': None}, {'_profile': {}},
                        {'_id': (3, ACTOR, '', '')}, {'_special': {}}, {'_nodes': {}},
                        {'_nodes': {'Blower': 'SteamBrake'}}, {'_special': {'Blower': (0, 1)}},
                        *({'Blower': v} for v in (None, True, -.01, 1.01, float('nan')))):
            d = {**desk(), **invalid}
            self.assertFalse(any(k.action for k in steam.keys('techniek', d)[2:4]))
            self.assertFalse(steam.valid_position(d, 'Blower', .6, .5))
        for role in ('Reverser', 'SteamBrake', 'SteamBrakeHook', 'CylinderCocks(Lever)'):
            self.assertFalse(steam.valid_position(desk(), role, 1, 0))
