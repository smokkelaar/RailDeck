"""A signed 8F winding wheel has separate target and mechanical feedback."""
from unittest import TestCase
from unittest.mock import Mock, patch

import cab
from controller import Control
from desk import Desk
from profiles import identify
from tests.test_german_cabs import fixture

ACTOR='RVM_TTC_8F_Engine_C'


class Wheel(TestCase):
    def setUp(self):
        self.enterContext(patch('controller.time.sleep'))
        self.focus=self.enterContext(patch('controller.active_game',return_value=True))
        self.enterContext(patch('controller.tap',side_effect=AssertionError('unexpected key')))
        self.sim,self.d=fixture(ACTOR,'',SteamWheel=0.,Reverser=0.,SteamBrakeInput=1.,
                                Throttle=0.,TrainBrake=1.,SteamEnabled=True)
        self.ctrl=Control(self.sim,Mock())
        self.addCleanup(self.ctrl.close)

    def keys(self):
        return cab.build('rijden',self.sim.profile,self.d)

    def press(self,index):
        action=self.keys()[index].action
        self.assertEqual(action[:2],('set','Reverser'))
        self.ctrl.perform(index,action,self.d['_id'])

    def test_signed_commands_and_actual_display(self):
        self.assertEqual(self.d['_nodes']['Reverser'],'Reverser_RailDriver')
        for index,target,actual in ((13,1/15,5.531609),(12,-1/15,-5.531609),(16,1,75),(18,-1,-75)):
            with self.subTest(index=index):
                self.sim.set.reset_mock()
                self.d.update(Reverser=0,SteamWheel=0)
                self.sim.set.side_effect=lambda n,v:self.d.update(Reverser=v,SteamWheel=actual)
                self.press(index)
                self.sim.set.assert_called_once_with('Reverser',target)
                self.ctrl.notice.assert_not_called()
                selected=16 if actual>0 else 18
                self.assertEqual(self.keys()[selected].detail,f'{abs(actual):.0f}%')
                self.assertTrue(self.keys()[selected].active)
                self.assertFalse(self.keys()[17].active)

    def test_progress_does_not_repeat_a_full_throw(self):
        self.sim.set.side_effect=lambda n,v:self.d.update(Reverser=v,SteamWheel=-12)
        self.press(18)
        self.sim.set.assert_called_once_with('Reverser',-1)
        self.ctrl.notice.assert_not_called()
        self.assertEqual(self.keys()[18].detail,'12%')

    def test_stationary_wheel_is_not_confirmed_by_target_alone(self):
        self.sim.set.side_effect=lambda n,v:self.d.update(Reverser=v)
        self.press(16)
        self.sim.set.assert_called_once_with('Reverser',1)
        self.ctrl.notice.assert_called_once_with(16,'Controleer')
        self.assertTrue(self.keys()[17].active)

    def test_interlocks_and_stale_step(self):
        for name,value in [('SteamEnabled',False),('Throttle',.1),('TrainBrake',.5),
                           ('SteamBrakeInput',.6),('SteamWheel',-10),('SteamWheel',None),
                           ('SteamWheel',76.),('SteamWheel',float('nan')),('speed',.045)]:
            with self.subTest(name=name,value=value):
                self.sim.read.side_effect=lambda key:value if key==name else self.d[key]
                self.press(16)
                self.sim.set.assert_not_called()
        self.sim.read.side_effect=lambda key:14.5 if key=='SteamWheel' else self.d[key]
        self.press(13)
        self.sim.set.assert_not_called()

    def test_return_through_mid_gear_and_end_stops(self):
        self.d.update(SteamWheel=-75.,Reverser=-1.)
        self.assertFalse(self.keys()[12].action)
        self.press(16)
        self.sim.set.assert_not_called()
        self.sim.set.side_effect=lambda n,v:self.d.update(Reverser=v,SteamWheel=75*v)
        self.press(17)
        self.assertTrue(self.keys()[17].active)
        self.press(16)
        self.assertFalse(self.keys()[13].action)
        self.assertTrue(self.keys()[16].active)

    def test_synthetic_brake_and_wheel(self):
        desk=Desk()
        self.addCleanup(desk.close)
        desk.practice(identify(ACTOR))
        desk.goto('rijden')
        def press(i):
            desk.down(i)
            desk.up(i)
        press(17)
        self.assertEqual(desk.d['SteamWheel'],75.)
        desk.demo.press(1,('set','TrainBrake',desk.demo.brakes[-1]))
        press(17)
        self.assertEqual(desk.d['SteamWheel'],0.)
        press(12)
        self.assertEqual(desk.d['SteamWheel'],-5.)
        self.assertEqual(desk.d['Reverser'],0.)
        press(16)
        self.assertEqual(desk.d['SteamWheel'],-5.)
        press(13)
        self.assertEqual(desk.d['SteamWheel'],0.)
        press(16)
        self.assertEqual(desk.d['SteamWheel'],75.)
