"""Only signal a confirmed passenger lighting selection on the TTC trailer."""
import unittest
from unittest.mock import Mock, call, patch

import lamps
import simulator
from cab import build
from controller import Control
from profiles import CATALOG
from tests.test_live_pages import confirmed


TTC = 'RVM_TTC_Doppelstock_766pbzfa_C'
PROFILE = next(p for p in CATALOG if p['short'] == '766 TTC')


class DoubleDeck(unittest.TestCase):
    def test_selected_mode_does_not_change_any_pushbutton(self):
        sim = simulator.Sim()
        data, _ = confirmed(sim, PROFILE, TTC, '')
        self.assertIn('CoachLights', sim.slow)
        self.assertNotIn('CoachLights', sim.fast)
        path = 'CurrentDrivableActor.Function.GetPassengerLighting'
        self.assertEqual(sim.fields['CoachLights'], (path, None))
        def keys():
            return build('licht', PROFILE, data)[16:21]
        original = [key.action for key in keys()]
        self.assertTrue(all(action[0] == 'hold' for action in original))
        for mode, local, on, level in (
            ('Trein aan', False, True, 1),
            ('Trein uit', False, False, 0),
            ('Bak aan', True, False, 1),
            ('Bak dim', True, False, .5),
            ('Bak uit', True, False, 0),
            ('Bak dim', True, True, .5),
        ):
            sample = dict(Intensity=level, bIsLocal=local, bIsLightingOn=on)
            data.update(simulator.decode([dict(NodeValid=True, Path=path, Values=sample)], sim.paths))
            self.assertEqual([(k.label, k.detail) for k in keys() if k.active], [(mode, f'{level:.0%}')])
            self.assertEqual([key.action for key in keys()], original)

    def test_ignore_ambiguous_data(self):
        valid = dict(Intensity=1, bIsLocal=False, bIsLightingOn=True)
        for data in (None, {}, '1', dict(valid, Intensity=True), dict(valid, bIsLocal=1),
                     dict(valid, bIsLightingOn=None), dict(valid, Intensity=.5),
                     dict(valid, bIsLocal=True, Intensity=.37), dict(valid, Intensity=float('nan'))):
            self.assertIsNone(lamps.passenger_mode(TTC, data))
        self.assertIsNone(lamps.passenger_mode('', valid))

    @patch('controller.time.sleep')
    @patch('controller.active_game', return_value=True)
    def test_desk_light_continues_only_after_the_middle_notch(self, focus, sleep):
        state = {'_id': 12, 'class': TTC, 'Cabine': 1}
        sim = Mock(snapshot=state, profile=PROFILE)
        sim.valid.return_value = True
        ctrl = Control(sim, Mock())
        self.addCleanup(ctrl.close)
        for readings, count in [([.5, 0], 2), ([0], 1), ([1], 1), ([.37], 1), ([.5, .5], 2)]:
            sim.set.reset_mock()
            sim.read.side_effect = readings
            ctrl.position(12, 'Cabine', 0, 12)
            self.assertEqual(sim.set.call_args_list, [call('Cabine', 0)] * count)
            self.assertEqual('Cabine' in ctrl.targets, readings[-1] == 0)
        for seat, focused in ((12, False), (13, True)):
            focus.return_value = focused
            state['_id'] = seat
            sim.set.reset_mock()
            sim.read.side_effect = [.5]
            ctrl.position(12, 'Cabine', 0, 12)
            sim.set.assert_called_once_with('Cabine', 0)
