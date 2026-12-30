"""Input sequences observed in live cabs, with simulated TSW feedback."""
import unittest
from unittest.mock import Mock, call, patch

from controller import Control


class CabCommands(unittest.TestCase):
    def test_voyager_key_and_keyboard_direction(self):
        from profiles import CATALOG
        from handles import direction_controls
        from cab import build
        p=next(x for x in CATALOG if x['short']=='XC 220')
        self.sim.profile=p
        d=self.sim.snapshot
        d['class']=p['aliases'][0]
        d.update(_profile=p,MasterKey=0,Reverser=1,CombinedHandle=-.75,
                 _handles={'CombinedHandle':(-.75,0,.25,1)},_special={'MasterKey':(0,1)})
        self.assertNotIn('Reverser',direction_controls('XC 220',''))
        self.assertEqual(build('rijden',p,d)[16].action,('key','W'))
        self.ctrl.perform(8,('set','MasterKey',1),42)
        self.sim.set.assert_called_once_with('MasterKey',1)

    def test_four_position_key_interlock(self):
        self.sim.profile={'short':'153 PRM','icm':False}
        d=self.sim.snapshot
        d.update(_profile=self.sim.profile,MasterKey=0,Reverser=0,Throttle=0,
                 _handles={'Throttle':(0,.1,1)},_special={'Reverser':(.25,.5,.75,0),'MasterKey':(0,1)})
        def action(name,value):self.ctrl.perform(8,('set',name,value),42)
        action('Reverser',.5)
        self.sim.set.assert_not_called()
        action('MasterKey',1)
        self.sim.set.assert_called_once_with('MasterKey',1)
        d['MasterKey']=1
        action('Reverser',.5)
        self.sim.set.assert_called_with('Reverser',.5)
        d['Reverser']=.5
        self.sim.set.reset_mock()
        action('MasterKey',0)
        d['Throttle']=.1
        action('Reverser',.75)
        d.update(Throttle=0,speed=1.)
        action('Reverser',0)
        self.sim.set.assert_not_called()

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
