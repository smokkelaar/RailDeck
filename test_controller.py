"""Input sequences observed in live cabs, with simulated TSW feedback."""
import unittest
from unittest.mock import Mock, call, patch

from controller import Control


class CabCommands(unittest.TestCase):
    def setUp(self):
        self.sim = Mock(snapshot={'_id': 42, 'speed': 0.}, profile={'short':'SNG 3','icm':False},
                        nodes={}, springs=set())
        self.sim.valid.return_value = True
        self.notice = Mock()
        self.ctrl = Control(self.sim, self.notice)
        self.addCleanup(self.ctrl.close)
        focus = patch('controller.active_game',return_value=True)
        self.focus = focus.start()
        self.addCleanup(focus.stop)

    def test_sng_at_detent_only(self):
        for want, stop in ((0., -.1), (-.8, 0), (-.9, -.1)):
            with self.subTest(want=want, stop=stop):
                self.sim.set.reset_mock()
                self.sim.read.side_effect = [stop, want]
                self.ctrl.position(4,'CombinedHandle',want,42)
                self.assertEqual(self.sim.set.call_args_list, [call('CombinedHandle',want)]*2)
                self.notice.assert_not_called()
        self.sim.read.side_effect = [-.4]
        self.sim.set.reset_mock()
        self.ctrl.position(4,'CombinedHandle',-.7,42)
        self.sim.set.assert_called_once_with('CombinedHandle',-.7)
        self.notice.assert_called_once_with(4,'Controleer')
        self.assertNotIn('CombinedHandle', self.ctrl.targets)

    def test_no_retry_into_traction_or_new_cab(self):
        self.ctrl.position(4, 'CombinedHandle', .2, 42)
        self.sim.read.assert_not_called()
        self.sim.read.return_value = -.1
        self.ctrl.position(4,'CombinedHandle',0.,43)
        self.focus.return_value = False
        self.ctrl.position(4,'CombinedHandle',0.,42)
        self.assertEqual(self.sim.set.call_count,3)

    def test_rocker_only_has_one_owner(self):
        self.sim.nodes = dict(HornHigh='Horn', HornLow='Horn')
        self.sim.springs = set(self.sim.nodes)
        for i, cmd in ((1,('hold','HornHigh',1,.5)), (2,('hold','HornLow',0,.5)),
                       (2,('up',)), (1,('up',))):
            self.ctrl.queue(i,cmd)
        self.ctrl.pending.join()
        self.assertEqual(self.sim.set.call_args_list,[
            call('HornHigh',1,'Interacting'), call('HornHigh',1),
            call('HornHigh',.5), call('HornHigh',0,'Interacting')])
        self.assertFalse(self.ctrl.active)

    def test_cannot_toggle_isolators_on_the_move(self):
        self.sim.snapshot['speed'] = 1.
        for n in ('PZBSwitch','SifaSwitch','DSDSwitch'):
            self.ctrl.perform(7, ('step',n,(0,1),1,True),42)
        self.ctrl.perform(7, ('enable_atb',),42)
        self.sim.set.assert_not_called()
        self.assertEqual(self.notice.call_args_list, [call(7,'Sta stil')]*4)

    def test_dynamic_brake_blocks_fresh_traction_command(self):
        self.sim.snapshot.update({'class':'AC4400CW_RVM_C', 'Throttle':.2})
        self.sim.read.return_value=-.2
        self.ctrl.position(25,'Throttle',.3,42)
        self.sim.set.assert_not_called()
        self.sim.read.return_value=.2
        self.ctrl.position(25,'Throttle',.3,42)
        self.sim.set.assert_called_once_with('Throttle',.3)
