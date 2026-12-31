"""Front/rear brake valve assignments for the Training Center Class 66."""
from unittest.mock import Mock, call, patch
from unittest import TestCase

from cab import build, ranges, sng_parking
from controller import Control
from handles import direction_controls, for_cab
from profiles import CATALOG
from protection import for_cab as protection
from simulator import Sim


class FreightCab(TestCase):
    def setUp(self):
        self.p=next(p for p in CATALOG if p['short']=='66 TTC')
        self.actor=self.p['aliases'][0]

    def ready(self,side):
        special={**direction_controls('66 TTC',side,self.actor),**protection(self.actor,side)}
        d={'_profile':self.p, 'class':self.actor, '_id':42, 'speed':0, 'Throttle':0,
           '_special':{n:steps for n,(_,steps) in special.items()},
           '_handles':{n:steps for n,(_,steps) in for_cab(self.actor,side).items()}}
        d.update({n:0 for n in special})
        return special,d

    def test_driver_end_and_hold(self):
        for end in ('F','B'):
            bindings,d=self.ready(end)
            self.assertEqual(bindings['BrakeRocker'],(end+'_AutoBrake (Irregular Lever)',(-1,0,1)))
            self.assertEqual(bindings['MasterKey'][0],'ReverserHandle_'+end)
            self.assertEqual(bindings['Reverser'][0],'Reverser_'+end)
            self.assertEqual(bindings['ParkApply'][0],'ParkingBrakeApply_'+end)
            self.assertEqual(bindings['ParkRelease'][0],'ParkingBrakeRelease_'+end)
            self.assertNotIn('brake', ranges(self.p,d))
            self.assertEqual([k.action for k in build('rijden',self.p,d)[27:30]],[
                ('hold','BrakeRocker',-1,0),('hold','BrakeRocker',1,0),('set','BrakeRocker',0)])
            for unknown in (None, float('nan'), 1.1):
                d['BrakeRocker']=unknown
                self.assertFalse(any(k.action for k in build('rijden',self.p,d)[27:30]))
        special,d=self.ready('')
        self.assertNotIn('BrakeRocker',special)
        self.assertNotIn('ParkApply',special)
        self.assertEqual(build('rijden',self.p,d)[27].action[0],'key')

    def test_actual_handbrake_feedback_and_transition(self):
        from tests.test_live_pages import confirmed
        for side in ('F','B'):
            with patch('simulator.key_path',return_value=Mock()):
                sim=Sim()
            d,_=confirmed(sim,self.p,self.actor,side)
            self.assertTrue({'hand','BrakeRocker','BP','BrakeCylinder1'}<=set(sim.fast))
            self.assertIn('Handbrake.ApplicationValue',sim.fields['hand'][0])
            self.assertNotIn('parkValve',sim.fields)
            self.assertNotIn('parkForce',sim.fields)
            for value,status in ((1,'Vast'),(.478,'…'),(0,'Los'),(.174,'…'),(.696,'…'),(1,'Vast'),
                                 (True,''),(None,''),(-1,''),(1.2,''),(float('nan'),'')):
                d.update(hand=value)
                self.assertEqual(sng_parking(d),status)
                self.assertEqual(build('menu',self.p,d)[21].detail,status or 'Controleer')
                self.assertEqual([k.active for k in build('techniek',self.p,d)[12:14]],
                                 [status=='Vast',status=='Los'])

    @patch('controller.active_game',return_value=True)
    def test_auto_brake_uses_the_cab_interaction_while_held(self,focus):
        for side in ('F','B'):
            bindings,d=self.ready(side)
            node=bindings['BrakeRocker'][0]
            for writable in (True,False):
                sim=Mock(profile=self.p,snapshot=d,nodes={'BrakeRocker':node},
                         pending_checks=['BrakeRocker'],springs=set(),confirmed=set(),lamps={})
                sim.valid.return_value=True
                with patch('simulator.endpoint_writable',side_effect=[True,writable]):
                    Sim.check_next(sim)
                self.assertEqual('BrakeRocker' in sim.springs,writable)
                ctrl=Control(sim,Mock())
                try:
                    keys=build('rijden',self.p,d)
                    for index,goal in ((27,-1),(28,1)):
                        ctrl.perform(index,keys[index].action,42)
                        ctrl.release(index)
                        calls=[call('BrakeRocker',goal),call('BrakeRocker',0)]
                        if writable:
                            calls=[call('BrakeRocker',1,'Interacting'),*calls,call('BrakeRocker',0,'Interacting')]
                        self.assertEqual(sim.set.call_args_list,calls)
                        sim.set.reset_mock()
                finally:
                    ctrl.close()

    @patch('controller.active_game',return_value=True)
    def test_spring_centre_and_no_old_cab_release(self, focus):
        _,d=self.ready('B')
        sim=Mock(profile=self.p,snapshot=d,nodes={},springs=set())
        sim.valid.return_value=True
        sim.set.side_effect=d.__setitem__
        ctrl=Control(sim,Mock())
        self.addCleanup(ctrl.close)
        for index,goal in ((27,-1),(28,1)):
            ctrl.perform(index,build('rijden',self.p,d)[index].action,42)
            self.assertEqual(d['BrakeRocker'],goal)
            ctrl.release(index)
            self.assertEqual(d['BrakeRocker'],0)
        ctrl.perform(27,build('rijden',self.p,d)[27].action,42)
        d['_id']=43
        sim.set.reset_mock()
        ctrl.release(27)
        sim.set.assert_not_called()
