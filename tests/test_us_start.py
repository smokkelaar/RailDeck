"""Brake valves and power switches on MBTA and NJT trains."""
from unittest import TestCase
from unittest.mock import Mock,call,patch
import cab
from controller import Control
from profiles import CATALOG
from protection import for_cab, startup
from tests.test_german_cabs import fixture


class USStart(TestCase):
    def setUp(self):
        self.enterContext(patch('controller.time.sleep'))
        self.focus=self.enterContext(patch('controller.active_game',return_value=True))
        self.enterContext(patch('controller.tap',side_effect=AssertionError('unexpected key')))

    def bench(self,actor):
        sim,d=fixture(actor,'',TrainBrake=.65,Throttle=0,ArrowHandle=0)
        for k,(node,levels) in for_cab(actor,'').items():
            d[k]=levels[0]
            d['_special'][k]=levels
            d['_nodes'][k]=node
            sim.confirmed.add(k)
        sim.set.side_effect=lambda n,v:d.update({n:v})
        ctrl=Control(sim,Mock())
        self.addCleanup(ctrl.close)
        return sim,d,ctrl

    def test_only_on_supported_cab_families(self):
        for p in CATALOG:
            roles=startup(p['short'])
            if p['short'] not in ('CTC-3','Arrow III','HSP46','F40PH'):
                self.assertEqual(roles,{})
                continue
            self.assertEqual(len(roles),3 if p['short']=='CTC-3' else 4)
            for actor in p['aliases']:
                sim,d,ctrl=self.bench(actor)
                if p['short']=='HSP46':d['TrainBrake']=.7
                for index,role in enumerate(roles,9):
                    key=cab.build('opstart',p,d)[index]
                    self.assertEqual(key.action,('set',role,1))
                    sim.set.reset_mock()
                    ctrl.perform(index,key.action,d['_id'])
                    self.assertEqual(sim.set.call_args_list,[call(role,1)])
                    self.assertEqual(d[role],1)
                    self.assertFalse(cab.build('opstart',p,d)[index].action)
                    ctrl.perform(index,key.action,d['_id'])
                    ctrl.perform(index,('set',role,0),d['_id'])
                    self.assertEqual(sim.set.call_count,1)
                ctrl.notice.assert_not_called()

    def test_uncertain_power_brake_or_current_cab_disables_the_command(self):
        for short,power,unsafe in (('CTC-3','Throttle',.125),('Arrow III','ArrowHandle',-.4),
                                  ('F40PH','Throttle',.125),('HSP46','Throttle',.125)):
            p=next(x for x in CATALOG if x['short']==short)
            sim,d,ctrl=self.bench(p['aliases'][0])
            if short=='HSP46':d['TrainBrake']=.7
            self.focus.return_value=True
            press=lambda:ctrl.perform(9,('set','USCutIn',1),d['_id'])
            for k,value in ((power,unsafe),(power,float('nan')),('TrainBrake',.5),
                            ('speed',.05),('speed',None),('USCutIn',None)):
                old=d[k]
                d[k]=value
                press()
                d[k]=old
            node=d['_nodes'].pop('USCutIn')
            press()
            d['_nodes']['USCutIn']=node
            self.focus.return_value=False
            press()
            sim.set.assert_not_called()

    def test_mbta_parking_contacts_are_not_the_returning_handle(self):
        for train,nodes in (('HSP46',('ParkingBrake_On','ParkingBrake_Off')),
                            ('F40PH',('ParkingBrakeSet','ParkingBrakeRelease'))):
            profile=next(x for x in CATALOG if x['short']==train)
            for actor in profile['aliases']:
                sim,d,ctrl=self.bench(actor)
                for idx,(role,node) in enumerate(zip(('ParkApply','ParkRelease'),nodes),12):
                    self.assertEqual(d['_nodes'][role],node)
                    d[role]=0
                    d.update(parkValve=2,parkForce=0)
                    keys=cab.build('techniek',profile,d)
                    self.assertTrue(keys[13].active)
                    self.assertFalse(keys[12].active)
                    self.assertEqual(keys[idx].action,('hold',role,1,0))
                    d.update(parkValve=1,parkForce=0)
                    self.assertFalse(any(k.active for k in cab.build('techniek',profile,d)[12:14]))
                    d['parkForce']=100
                    self.assertTrue(cab.build('techniek',profile,d)[12].active)
                    sim.set.reset_mock()
                    d['speed']=.5
                    ctrl.perform(idx,keys[idx].action,d['_id'])
                    sim.set.assert_not_called()
                    d['speed']=0.
                    ctrl.perform(idx,keys[idx].action,d['_id'])
                    ctrl.release(idx)
                    self.assertEqual(sim.set.call_args_list,[call(role,1),call(role,0)])

    def test_inserted_hsp46_handle_can_still_be_locked(self):
        sim,d,ctrl=self.bench('RVM_BOW_MBTA_HSP46_C')
        d.update(MasterKey=1,Reverser=.5,DirectionEnabled=False)
        key=cab.build('rijden',sim.profile,d)[16]
        self.assertEqual(key.detail,'Geblokkeerd')
        self.assertEqual(key.action,('set','Reverser',1))
        ctrl.perform(16,key.action,d['_id'])
        ctrl.notice.assert_called_once_with(16,'Geblokkeerd')
        sim.set.assert_not_called()
        # A fresh cab reading takes precedence over a stale key image.
        d['DirectionEnabled']=True
        ctrl.perform(16,key.action,d['_id'])
        sim.set.assert_called_once_with('Reverser',1)
        self.assertTrue(cab.build('rijden',sim.profile,d)[16].active)
        sim.set.reset_mock()
        sim.read.side_effect=lambda field:False if field=='DirectionEnabled' else d[field]
        ctrl.perform(17,('set','Reverser',.5),d['_id'])
        sim.set.assert_not_called()
