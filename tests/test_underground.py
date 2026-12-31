"""Tests for 1972 stock, including the cold cab and signed lamp values."""
import unittest
from unittest.mock import Mock,patch,call

from cab import axis_action,build
from controller import Control
from desk import Desk
import handles
from profiles import CATALOG

LU=next(p for p in CATALOG if p['short']=='LU 1972')


class Underground(unittest.TestCase):
    @patch('controller.active_game',return_value=True)
    @patch('controller.time.sleep')
    def test_ep_max_while_moving(self,delay,focus):
        for actor in LU['aliases']:
            levels=handles.for_cab(actor,'')['CombinedHandle'][1]
            d={'_id':1,'_profile':LU,'speed':.7,'class':actor,'CombinedHandle':0.,
               '_handles':{'CombinedHandle':levels},'_special':{},'TubeDeadman':1}
            sim=Mock(snapshot=d,profile=LU,last=float('inf'))
            controller=Control(sim,Mock())
            self.addCleanup(controller.close)
            for feedback,success in (([-.111100003,-.44440001],True),
                                     ([-.1111,-.2222,-.3333,-.4444],True),
                                     ([-.1111,-.1111],False),([-.5555],False)):
                with self.subTest(actor=actor,readings=feedback):
                    sim.set.reset_mock()
                    sim.read.side_effect=feedback
                    controller.notice.reset_mock()
                    cmd=axis_action(LU,d,'brake',1.)
                    self.assertEqual(cmd,('set','CombinedHandle',-.4444))
                    controller.perform(20,cmd,1)
                    self.assertEqual(sim.set.call_args_list,
                                     [call('CombinedHandle',-.4444)]*len(feedback))
                    self.assertEqual('CombinedHandle' in controller.targets,success)
                    if not success:controller.notice.assert_called_once_with(20,'Controleer')

    def test_external_emergency_and_release_in_demo(self):
        desk=Desk()
        self.addCleanup(desk.close)
        for train in CATALOG:
            if train['short']!='LU 1972' and train['short'] not in handles.VALVE_STOPS:continue
            with self.subTest(train=train['short']):
                desk.practice(train)
                desk.switch('emergency',True)
                desk.switch('emergency',False)
                self.assertEqual(desk.d['TrainBrake'],1)
                if train is LU:
                    self.assertTrue(build('opstart',LU,desk.d)[18].active)
                    self.assertFalse(axis_action(LU,desk.d,'brake',0))
                desk.down(29)
                desk.up(29)
                self.assertEqual(desk.d['TrainBrake'],0)

    def test_demo_cold_cab_and_lamps(self):
        desk=Desk()
        self.addCleanup(desk.close)
        desk.practice(LU)
        def press(page,index):
            desk.goto(page)
            desk.down(index)
            desk.up(index)
        for label in ('Links','Beide','Rechts','Uit'):
            press('rijden',12)
            self.assertEqual(desk.keys()[12].detail,label)
        press('opstart',17)
        self.assertEqual(desk.d['TubeBrake'],-1)
        self.assertFalse(axis_action(LU,desk.d,'brake',0))
        self.assertFalse(axis_action(LU,desk.d,'power',1))
        press('opstart',18)
        press('opstart',19)
        press('opstart',21)
        self.assertAlmostEqual(desk.d['TubeBrake'],-.4444)
        press('rijden',29)
        self.assertEqual(desk.d['TrainBrake'],0.)

    @patch('controller.time.sleep')
    def test_special_positions_do_not_overlap_normal_axes(self,delay):
        actor=LU['aliases'][0]
        controls=handles.direction_controls('LU 1972','')
        d={'_id':1,'_profile':LU,'_special':{n:v for n,(_,v) in controls.items()},
           'speed':0.,'class':actor,'CombinedHandle':-1.,'TubeDeadman':0,
           '_handles':{'CombinedHandle':handles.for_cab(actor,'')['CombinedHandle'][1]}}
        sim=Mock(snapshot=d,profile=LU)
        notices=Mock()
        control=Control(sim,notices)
        self.addCleanup(control.close)
        start=build('opstart',LU,d)
        self.assertEqual([k.action[2] for k in start[17:22]],list(handles.TUBE_BRAKES))
        control.perform(19,start[19].action,1)
        notices.assert_called_with(19,'Dodeman')
        d.update(TubeDeadman=1,speed=1.)
        control.perform(19,start[19].action,1)
        notices.assert_called_with(19,'Sta stil')
        d['speed']=0
        control.perform(25,('set','CombinedHandle',.1111),1)
        sim.set.assert_not_called()
        sim.read.return_value=-.6666
        control.perform(19,start[19].action,1)
        sim.set.assert_called_once_with('CombinedHandle',-.6666)
        for v in (-1,-.7777,-.6666,-.5555):
            d.update(CombinedHandle=v)
            self.assertFalse(axis_action(LU,d,'power',1))
            self.assertFalse(axis_action(LU,d,'brake',0))
        d.update(CombinedHandle=-.4444)
        self.assertEqual(axis_action(LU,d,'brake',0),('set','CombinedHandle',0.))
