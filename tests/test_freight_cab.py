"""Front/rear brake valve assignments for the Training Center Class 66."""
from unittest.mock import Mock, patch
from unittest import TestCase

from cab import build, ranges
from controller import Control
from handles import direction_controls, for_cab
from profiles import CATALOG
from protection import for_cab as protection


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
