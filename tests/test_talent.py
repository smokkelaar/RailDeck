"""Calibrated reverser and activation contacts on the 425 and 4024."""
from unittest.mock import Mock, patch
import unittest

from cab import build
from controller import Control
from handles import direction_controls, for_cab
from profiles import CATALOG


def fixture(short):
    p=next(p for p in CATALOG if p['short']==short)
    actor=p['aliases'][0]
    special=direction_controls(short,'',actor)
    d=dict(_id=12, _profile=p, speed=0., CombinedHandle=.1,
           _handles={k:v[1] for k,v in for_cab(actor,'').items()},
           _special={k:v[1] for k,v in special.items()})
    d['class']=actor
    return p,d


class DeskActivation(unittest.TestCase):
    @patch('controller.active_game', return_value=True)
    @patch('controller.time.sleep')
    def test_hud_feedback_takes_priority_over_master_switch(self, delay, focus):
        p,d=fixture('ÖBB 4024')
        d.update(Reverser=.5, MasterKey=1, CabEnable=1, CabActive=False)
        sim=Mock(profile=p, snapshot=d, slow_sample=float('inf'))
        sim.valid.return_value=True
        sim.read.side_effect=d.__getitem__
        sim.set.side_effect=d.__setitem__
        ctrl=Control(sim,Mock())
        self.addCleanup(ctrl.close)
        def forward():
            ctrl.perform(16,build('rijden',p,d)[16].action,12)
        self.assertEqual(build('opstart',p,d)[16].detail,'Uit')
        forward()
        sim.set.assert_not_called()
        d.update(CabActive=True,CabEnable=.5)
        self.assertTrue(build('opstart',p,d)[16].active)
        forward()
        sim.set.assert_called_once_with('Reverser',1)
        d.update(BrakeHandle=0,BrakeValve=.5)
        ctrl.perform(17,build('opstart',p,d)[17].action,12)
        self.assertEqual(d['BrakeHandle'],1)

    @patch('controller.active_game', return_value=True)
    @patch('controller.time.sleep')
    def test_door_buttons_lock_before_changing_sides(self, delay, focus):
        p,d=fixture('ÖBB 4024')
        d['_special']['DoorSide']=(0,.25,.5,.75,1)
        d['DoorSide']=0
        sim=Mock(profile=p, snapshot=d, slow_sample=float('inf'))
        sim.valid.return_value=True
        sim.read.side_effect=d.__getitem__
        sim.set.side_effect=d.__setitem__
        ctrl=Control(sim,Mock())
        self.addCleanup(ctrl.close)
        for i,expected in [(8,.25),(9,.25),(8,0),(9,.75),(8,.75),(9,1)]:
            action=build('rijden',p,d)[i].action
            if action:ctrl.perform(i,action,12)
            self.assertEqual(d['DoorSide'],expected)
        sim.set.reset_mock()
        ctrl.perform(8,('set','DoorSide',.5),12)
        d['speed']=.05
        ctrl.perform(8,('set','DoorSide',.25),12)
        d['speed']=0
        sim.read.side_effect=lambda name:.75 if name=='DoorSide' else d[name]
        ctrl.perform(8,('set','DoorSide',.25),12)
        sim.set.assert_not_called()

    @patch('controller.active_game', return_value=True)
    @patch('controller.time.sleep')
    def test_retry_only_at_minimum_braking(self, delay, focus):
        for train in ('BR 425','ÖBB 4024'):
            p,d=fixture(train)
            d['CombinedHandle']=.5
            sim=Mock(profile=p, snapshot=d, last=float("inf"))
            sim.valid.return_value=True
            ctrl=Control(sim,Mock())
            self.addCleanup(ctrl.close)
            for first,writes in ((.400999993,2),(.405,2),(.1,1),(0.,1),(.38,1),(.5,1)):
                sim.read.side_effect=[first,.1]
                sim.set.reset_mock()
                ctrl.position(23,'CombinedHandle',.1,12)
                self.assertEqual(sim.set.call_count,writes,(train,first))
                for cmd in sim.set.call_args_list:
                    self.assertEqual(cmd.args,('CombinedHandle',.1))
            sim.set.reset_mock()
            sim.read.side_effect=[.401]
            ctrl.position(23,'CombinedHandle',.1,13)
            sim.set.assert_called_once_with('CombinedHandle',.1)

    @patch('controller.active_game', return_value=True)
    @patch('controller.time.sleep')
    def test_cross_coast_and_minimum_brake_once_in_order(self, delay, focus):
        p,d=fixture('BR 425')
        d.update(CombinedHandle=.69,speed=1.)
        sim=Mock(profile=p, snapshot=d, last=float("inf"))
        sim.valid.return_value=True
        ctrl=Control(sim,Mock())
        self.addCleanup(ctrl.close)
        for readings,goal,success in [([.5,.401,.1],.1,True),([.5,.401],.405,True),
                ([.401,.5],.1,False),([.5,.5],.1,False),([.49],.1,False),
                ([.5,.401,0.],.1,False),([.5,.401,.401],.1,False)]:
            sim.read.side_effect=readings
            sim.set.reset_mock()
            ctrl.position(23,'CombinedHandle',goal,12)
            self.assertEqual('CombinedHandle' in ctrl.targets,success)
            self.assertEqual(sim.set.call_count,len(readings))
            for cmd in sim.set.call_args_list:
                self.assertEqual(cmd.args,('CombinedHandle',goal))
        sim.set.reset_mock()
        sim.read.side_effect=[.5,.401]
        focus.side_effect=[True,False]
        ctrl.position(23,'CombinedHandle',.1,12)
        self.assertEqual(sim.set.call_count,2)
        self.assertNotIn('CombinedHandle',ctrl.targets)

    def test_out_and_neutral_are_distinct(self):
        p,d=fixture('BR 425')
        d.update(Reverser=.330000013)
        self.assertEqual(build('opstart',p,d)[8].action, ('set','Reverser',.66))
        self.assertFalse(any(k.active for k in build('rijden',p,d)[16:19]))
        d['Reverser']=.66
        self.assertTrue(build('rijden',p,d)[17].active)
        self.assertEqual(build('opstart',p,d)[8].action, ('set','Reverser',.33))

    @patch('controller.active_game', return_value=True)
    @patch('controller.time.sleep')
    def test_return_to_coast_from_confirmed_braking(self, delay, focus):
        p,d=fixture('ÖBB 4024')
        sim=Mock(profile=p, snapshot=d, last=float("inf"))
        sim.valid.return_value=True
        ctrl=Control(sim,Mock())
        self.addCleanup(ctrl.close)
        for start,value,writes in ((.101,.41,2),(.1,.401,2),(.1,.3,1),(.1,0,1),(0,.41,1)):
            d['CombinedHandle']=start
            sim.read.side_effect=[value,.5]
            sim.set.reset_mock()
            ctrl.position(29,'CombinedHandle',.5,12)
            self.assertEqual(sim.set.call_count,writes,(start,value))
            for cmd in sim.set.call_args_list:
                self.assertEqual(cmd.args,('CombinedHandle',.5))

    @patch('controller.active_game', return_value=True)
    @patch('controller.time.sleep')
    def test_return_to_coast_from_traction(self, delay, focus):
        p,d=fixture('ÖBB 4024')
        d.update(CombinedHandle=.64,speed=1.6)
        sim=Mock(profile=p, snapshot=d, last=float("inf"))
        sim.valid.return_value=True
        ctrl=Control(sim,Mock())
        self.addCleanup(ctrl.close)
        for readings,goal,success in [([.58999997,.5],.5,True),([.59,.59],.5,False),
            ([.59,.5,.41,.101],.1,True),([.59,.405],.5,False),([.64],.5,False)]:
            sim.read.side_effect=readings
            sim.set.reset_mock()
            ctrl.position(26,'CombinedHandle',goal,12)
            self.assertEqual('CombinedHandle' in ctrl.targets,success)
            self.assertEqual(sim.set.call_count,len(readings))
            for cmd in sim.set.call_args_list:
                self.assertEqual(cmd.args,('CombinedHandle',goal))

    @patch('controller.active_game', return_value=True)
    @patch('controller.time.sleep')
    def test_secondary_brake_only_with_service_brake_applied(self, delay, focus):
        p,d=fixture('ÖBB 4024')
        d.update(Reverser=1, MasterKey=1, CabEnable=1, BrakeHandle=0, BrakeValve=.5)
        sim=Mock(profile=p, snapshot=d, slow_sample=float('inf'))
        sim.valid.return_value=True
        sim.read.side_effect=d.__getitem__
        def move(node,goal):
            d[node]=.25 if node=='BrakeValve' and abs(goal-d[node])==.5 else goal
        sim.set.side_effect=move
        ctrl=Control(sim,Mock())
        self.addCleanup(ctrl.close)
        def press(index):
            ctrl.perform(index,build('opstart',p,d)[index].action,12)
        press(18)
        sim.set.assert_not_called()
        press(17)
        self.assertEqual(d['BrakeHandle'],1)
        press(18)
        self.assertEqual(d['BrakeValve'],0)
        self.assertEqual(sim.set.call_count,3)
        press(17)
        self.assertEqual(d['BrakeHandle'],1)
        for field,bad in [('speed',.2),('CombinedHandle',.3),('MasterKey',0),('CabEnable',.5)]:
            old=d[field]
            d[field]=bad
            press(19)
            self.assertEqual(d['BrakeValve'],0)
            d[field]=old
        for target in (.25,.75,1,2):
            ctrl.perform(19,('set','BrakeValve',target),12)
        self.assertEqual(sim.set.call_count,3)
        press(19)
        self.assertEqual(d['BrakeValve'],.5)
        press(17)
        self.assertEqual(d['BrakeHandle'],1)
        d['Reverser']=.5
        press(17)
        self.assertEqual(d['BrakeHandle'],0)

    @patch('controller.active_game', return_value=True)
    def test_activation_never_selects_uncouple(self, focus):
        p,d=fixture('ÖBB 4024')
        d.update(Reverser=.5, MasterKey=0, CabEnable=.5)
        self.assertEqual(d['_special']['CabEnable'],(.5,1))
        self.assertEqual(build('rijden',p,d)[17].label,'Uit')
        sim=Mock(profile=p, snapshot=d, slow_sample=float('inf'))
        sim.valid.return_value=True
        sim.read.side_effect=d.__getitem__
        sim.set.side_effect=d.__setitem__
        ctrl=Control(sim,Mock())
        self.addCleanup(ctrl.close)
        def select(index):
            page='rijden' if index in (17,18) else 'opstart'
            ctrl.perform(index,build(page,p,d)[index].action,12)

        select(16)
        sim.set.assert_not_called()
        select(8)
        self.assertEqual(d['MasterKey'],1)
        select(18)
        self.assertEqual(d['Reverser'],.5)
        select(16)
        self.assertEqual(d['CabEnable'],1)
        ctrl.perform(16,('set','CabEnable',0),12)
        select(8)
        self.assertEqual(d['MasterKey'],1)
        self.assertEqual(d['CabEnable'],1)
        select(18)
        self.assertEqual(d['Reverser'],0)
        select(16)
        self.assertEqual(d['CabEnable'],1)
        select(17)
        d['speed']=2.
        select(16)
        self.assertEqual(d['CabEnable'],1)
        d.update(speed=0., CombinedHandle=.75)
        select(16)
        self.assertEqual(d['CabEnable'],1)
        d['CombinedHandle']=.5
        select(16)
        select(8)
        self.assertEqual((d['MasterKey'],d['CabEnable']),(0,.5))
        self.assertFalse(any(args.args==('CabEnable',0) for args in sim.set.call_args_list))
