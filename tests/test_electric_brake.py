"""Calibrated electric brake positions remain separate from the service brake."""
import unittest
from unittest.mock import Mock, call, patch

import handles
from cab import build
from controller import Control
from profiles import CATALOG


class ElectricBrake(unittest.TestCase):
    def test_menu_shows_the_two_brakes_independently(self):
        p=next(p for p in CATALOG if p['short']=='BR 146.2')
        d={'_profile':p, '_special':{'DynamicBrake':(.1,.2,.8), 'ParkApply':(1,0)},
           'DynamicBrake':.8,'parkValve':2,'parkForce':0}
        keys=build('menu',p,d)
        self.assertEqual(keys[19].detail,'100%')
        self.assertTrue(keys[19].active)
        self.assertEqual(keys[21].detail,'Los')
        self.assertFalse(keys[21].active)
        self.assertEqual(keys[21].action,('page','techniek'))
        self.assertEqual(keys[19].action,('page','techniek'))
        d.update(DynamicBrake=.1,parkForce=240,parkValve=1)
        keys=build('menu',p,d)
        self.assertEqual((keys[19].detail,keys[21].detail),('Los','Vast'))
        d.update(DynamicBrake=None,parkForce=None)
        keys=build('menu',p,d)
        self.assertEqual((keys[19].detail,keys[21].detail),('Geen stand','Controleer'))

    def test_exact_cab_steps_and_no_emergency(self):
        for profile in CATALOG:
            for actor in profile['aliases']:
                for side in ('', 'F', 'B'):
                    with self.subTest(actor=actor, side=side):
                        roles=handles.direction_controls(profile['short'],side,actor)
                        if profile['short'] in ('766 TTC','DB 766'):
                            expected='DynamicBrake'
                        elif profile['short'] in ('BR 146.2','146 TTC','BR 185.2','BR 185.5','ÖBB 1116') and side:
                            expected='DynamicBrake_'+side
                        else:
                            self.assertNotIn('DynamicBrake',roles)
                            continue
                        node,steps=roles['DynamicBrake']
                        self.assertEqual(node,expected)
                        self.assertEqual((steps[0],steps[-1]),(.1,.8))
                        d={'_profile':profile,'_special':{'DynamicBrake':steps},'DynamicBrake':.275}
                        for page,ix in (('opstart',18),('techniek',10)):
                            keys=build(page,profile,d)
                            for k,delta in zip(keys[ix:ix+2],(-1,1)):
                                self.assertEqual(k.action,('step','DynamicBrake',steps,delta,False))
                        self.assertEqual(build('techniek',profile,d)[20].action,('set','DynamicBrake',.1))
                        for unknown in (None, float('nan'), .95, 1):
                            d['DynamicBrake']=unknown
                            keys=build('techniek',profile,d)
                            self.assertFalse(any(k.action[1:2]==('DynamicBrake',) for k in keys))

    @patch('controller.active_game', return_value=True)
    def test_readback_and_cab_change(self, focus):
        profile=next(p for p in CATALOG if p['short']=='DB 766')
        steps=handles.direction_controls('DB 766','')['DynamicBrake'][1]
        d={'_id':1,'_profile':profile,'_special':{'DynamicBrake':steps},'DynamicBrake':.275}
        sim=Mock(profile=profile,snapshot=d)
        sim.valid.return_value=True
        ctrl=Control(sim,Mock())
        self.addCleanup(ctrl.close)
        keys=build('techniek',profile,d)
        for actual,index,vehicle in [(1,20,1),(.1,11,2),(.35,11,1),(.425,10,1),(.35,20,1)]:
            sim.read.return_value=actual
            ctrl.perform(index,keys[index].action,vehicle)
        self.assertEqual(sim.set.call_args_list,[call('DynamicBrake',v) for v in (.425,.35,.1)])
        focus.return_value=False
        ctrl.perform(11,keys[11].action,1)
        self.assertEqual(sim.set.call_count,3)
