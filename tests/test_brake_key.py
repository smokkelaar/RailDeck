"""The Dosto brake key is independent from the reverser handle and ICM brake pin."""
import unittest
from unittest.mock import Mock, patch

from cab import build
from controller import Control
from demo import Demo
from handles import direction_controls, for_cab
from profiles import CATALOG
from simulator import SimError


TRAILERS = [p for p in CATALOG if p['short'] in ('DB 766', '766 TTC')]


class TrailerBrakeKey(unittest.TestCase):
    def test_only_confirmed_nodes_on_both_trailers(self):
        self.assertEqual(len(TRAILERS), 2)
        for p in TRAILERS:
            for actor in p['aliases']:
                with self.subTest(actor=actor):
                    special = direction_controls(p['short'], '', actor)
                    self.assertEqual(special['MasterKey'][0], 'ReverserHandle')
                    self.assertEqual(special['BrakeCutIn'], ('MasterKey', (0, 1)))
                    d = dict(_profile=p, BrakeCutIn=0, TrainBrake=.8, MasterKey=1,
                             _handles={k:v[1] for k,v in for_cab(actor,'').items()})
                    self.assertNotEqual(build('opstart', p, d)[16].label, 'Remsleutel')
                    d['_special'] = {k:v[1] for k,v in special.items()}
                    keys = build('opstart', p, d)
                    self.assertEqual(keys[16].action, ('set', 'BrakeCutIn', 1))
                    self.assertEqual(keys[17].action, ('set', 'TrainBrake', .8))
                    self.assertTrue(keys[8].active)
                    self.assertFalse(keys[16].active)
                    d['BrakeCutIn'] = 1
                    self.assertEqual(build('opstart', p, d)[16].action, ('set', 'BrakeCutIn', 0))

    @patch('controller.active_game', return_value=True)
    def test_recheck_at_time_of_command(self, focus):
        p = TRAILERS[0]
        d = dict(_profile=p, _id=42, speed=0, _special={'BrakeCutIn':(0,1)},
                 _handles={'Throttle': (0,.1,1.), 'TrainBrake': (.1,.8)})
        sim = Mock(snapshot=d, profile=p)
        sim.valid.return_value = True
        notice = Mock()
        ctrl = Control(sim, notice)
        self.addCleanup(ctrl.close)
        action = ('set', 'BrakeCutIn', 1)
        for readings in ([.1], [0, .1], [0, .8, .2], [0, .8, None], [0, .8, float('nan')], [SimError('offline')]):
            sim.read.side_effect = readings
            ctrl.perform(16, action, 42)
            sim.set.assert_not_called()
        for focus.return_value, vehicle in [(False,42), (True,43), (True,42)]:
            sim.read.side_effect = [0, .80000001, .001]
            ctrl.perform(16, action, vehicle)
        sim.set.assert_called_once_with('BrakeCutIn', 1)

    def test_offline_startup(self):
        for p in TRAILERS:
            demo = Demo(p)
            d = demo.snapshot
            def press(i):
                return demo.press(i, build('opstart', p, d)[i].action)
            self.assertEqual(press(16), 'Max. rem')
            self.assertEqual(press(17), '')
            self.assertEqual(press(16), '')
            self.assertEqual(d['BrakeCutIn'], 0)
            self.assertEqual(d['MasterKey'], 1)
            press(29)
            demo.tick(8)
            self.assertTrue(d['lock'])
            self.assertEqual(press(25), 'Remsleutel')
            press(17)
            press(16)
            press(29)
            demo.tick(8)
            self.assertEqual(press(25), '')
            demo.tick(4)
            self.assertGreater(d['speed'], 0)
            self.assertEqual(press(16), 'Sta stil')
