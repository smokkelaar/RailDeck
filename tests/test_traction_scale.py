"""Calibrated desktop and joystick power positions for the German cabs."""
from unittest.mock import Mock, patch
import unittest

import cab
from controller import Control
import handles
from profiles import CATALOG


def fixture(p,actor):
    h=handles.for_cab(actor,'F')
    special=handles.direction_controls(p['short'],'F',actor)
    d=dict(_id=12,_profile=p,speed=0.,Throttle=0.,
           _handles={k:v[1] for k,v in h.items()},
           _special={k:v[1] for k,v in special.items()})
    d['class']=actor
    return d


class PowerSteps(unittest.TestCase):
    def test_display_pickup_and_requested_position(self):
        for p in CATALOG:
            for actor in p['aliases']:
                d=fixture(p,actor)
                steps=d['_handles'].get('Throttle',())
                if not handles.traction_scale(p['short'],steps):continue
                with self.subTest(actor=actor):
                    ice=p['short']=='ICE T'
                    for value,caption in [(0,'Uit'),(.1,'Min'),(.19,'14%' if ice else '10%'),
                                          (.28,'24%' if ice else '20%'),(1,'100%')]:
                        d['Throttle']=value
                        for key in cab.build('rijden',p,d)[24:27]:
                            self.assertEqual(key.detail,caption)
                        axis=cab.normalized(p,d)['power']
                        self.assertEqual(cab.axis_action(p,d,'power',axis),('set','Throttle',value))
                    if not ice:
                        for i,step in enumerate(steps[2:],1):
                            self.assertEqual(cab.axis_action(p,d,'power',i/10),('set','Throttle',step))
                    d['Throttle']=.19+1e-8
                    keys=cab.build('standen',p,d)[8:16]
                    self.assertEqual(len(set(k.action for k in keys)),8)
                    self.assertEqual(keys[1].detail,'14%' if ice else '10%')
                    self.assertTrue(keys[1].active)
                    self.assertEqual(keys[1].action,('set','Throttle',.19))

    @patch('controller.active_game', return_value=True)
    @patch('controller.time.sleep')
    def test_taurus_does_not_cache_rejected_power(self, delay, focus):
        p=next(x for x in CATALOG if x['short']=='ÖBB 1116')
        d=fixture(p,p['aliases'][0])
        sim=Mock(profile=p,snapshot=d)
        sim.valid.return_value=True
        sim.read.side_effect=d.__getitem__
        sim.set.side_effect=d.__setitem__
        ctrl=Control(sim,Mock())
        self.addCleanup(ctrl.close)
        for value in (.33,.66):
            d.update(Reverser=value,Throttle=0.)
            ctrl.position(25,'Throttle',.1,12)
            self.assertNotIn('Throttle',ctrl.targets)
        sim.set.assert_not_called()
        for value in (0.,1.):
            d.update(Reverser=value,Throttle=0.)
            ctrl.position(25,'Throttle',.19,12)
            self.assertEqual(d['Throttle'],.19)
            d['Reverser']=.66
            ctrl.position(24,'Throttle',.1,12)
            self.assertEqual(d['Throttle'],.1)
            ctrl.position(26,'Throttle',0,12)
            self.assertEqual(d['Throttle'],0)
