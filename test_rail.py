"""Interaction tests. No game, physical controller or window required."""
import unittest
from unittest.mock import patch
from cab import build, fleet, ranges, normalized, axis_action, PAGES, GROUPS, TSC_MAP
from profiles import CATALOG, identify, BY_CLASS
from desk import Desk
from windows_io import SCAN
import handles, lamps

class Interaction(unittest.TestCase):
    def setUp(self):
        self.desk=Desk()

    def tearDown(self):
        self.desk.close()

    def test_inventory(self):
        self.assertEqual(len(CATALOG),46)
        self.assertEqual(len(BY_CLASS),77)
        names=set()
        for region in GROUPS:
            page=fleet(region,CATALOG[0])
            self.assertEqual(len(page),32)
            for k in page[8:31]:
                if k.action:names.add(k.action[1])
        self.assertEqual(names,set(p['name'] for p in CATALOG))

    def test_all_live_bindings(self):
        known=set()
        for p in CATALOG:
            for actor in p['aliases']:
                self.assertIs(p,identify(actor))
                self.assertIs(p,identify(actor+'_23'))
                for cab in ('F','B',''):
                    h=handles.for_cab(actor,cab)
                    lights=lamps.for_cab(actor,cab)
                    if h:known.add(actor)
                    d={'vehicle':'cab','class':actor,'speed':0.,'_nodes':{n:t[0] for n,t in lights.items()},
                       '_lamps':{n:t[1] for n,t in lights.items()},
                       '_handles':{n:t[1] for n,t in h.items()}}
                    d.update({k:0. for k in lights})
                    for k,(node,steps) in h.items():
                        d[k]=handles.neutral(actor) if k=='CombinedHandle' else steps[0]
                    for page in set(PAGES)-{'fleet'}:
                        keys=build(page,p,d)
                        self.assertEqual(len(keys),32)
                        for key in keys:
                            cmd=key.action
                            if not cmd:continue
                            if cmd[0]=='key':
                                self.assertTrue(set(cmd[1].split('+')).issubset(SCAN),cmd)
                            if cmd[0] in ('hold','step','set') and not p['icm']:
                                self.assertIn(cmd[1],set(lights)|set(h))
                        if page=='licht' and not p['icm']:
                            self.assertEqual(len([k for k in keys[16:24] if k.action]),len(lights))
                    if 'CombinedHandle' in h:
                        self.assertEqual(axis_action(p,d,'brake',1)[2],h['CombinedHandle'][1][0])
                        self.assertEqual(axis_action(p,d,'power',1)[2],h['CombinedHandle'][1][-1])
        self.assertGreaterEqual(len(known),69)

    @patch('windows_io.tap',side_effect=AssertionError('keyboard in demo'))
    @patch('simulator.Sim.request',side_effect=AssertionError('HTTP in demo'))
    def test_demo_cabs(self,*unused):
        desk=self.desk
        for p in CATALOG:
            desk.practice(p)
            desk.axis('power',1)
            desk.demo.tick(9)
            speed=abs(desk.d['speed'])
            self.assertGreater(speed,1,p['name'])
            desk.axis('power',0)
            desk.axis('brake',1)
            desk.demo.tick(20)
            self.assertAlmostEqual(desk.d['speed'],0)
            desk.axis('brake',0)
            for role in TSC_MAP:
                desk.switch(role,True)
                desk.switch(role,False)
            for page in PAGES:
                desk.goto(page)
                self.assertEqual(len(desk.keys()),32)
                if page=='fleet':continue
                for i,key in enumerate(desk.keys()):
                    if key.action and key.action[0] not in ('page','config','auto','launch','fleet','exit','pick'):
                        desk.down(i,key.action)
                        desk.up(i)
            self.assertIsNone(desk.sim)
            self.assertIsNone(desk.ctrl)

    def test_shared_levers(self):
        desk=self.desk
        panel=desk.panel
        cfg={'axes':{'power':['X',0,1],'brake':['Y',1,0]},'enabled':True,
             'buttons':{'1':'horn','2':'emergency'}}
        def sample(x=0,y=1,b=(),focus=True):
            panel.sample(('TSC-X',{'X':x,'Y':y},set(b)),cfg,1.,focus)
        sample(1,0,(2,))
        self.assertEqual(desk.d['Throttle'],0)
        self.assertEqual(desk.d['TrainBrake'],.3)
        sample()
        sample(.8,b=(1,))
        self.assertEqual(desk.d['HornHigh'],1)
        self.assertGreater(desk.d['Throttle'],.6)
        desk.down(26)
        desk.up(26)
        sample(.79)
        self.assertEqual(desk.d['Throttle'],0)
        sample(.77)
        self.assertEqual(desk.d['Throttle'],0)
        sample()
        sample(.8,b=(1,))
        self.assertEqual(desk.d['HornHigh'],1)
        panel.sample(None,cfg,2.)
        self.assertEqual(desk.d['HornHigh'],0)
        desk.down(26)
        desk.up(26)
        sample()
        sample(.6,focus=False)
        self.assertEqual(desk.d['Throttle'],0)
        sample(.6)
        self.assertEqual(desk.d['Throttle'],0)
        sample()
        sample(0,0)
        self.assertEqual(desk.d['TrainBrake'],.8)
        desk.down(29)
        desk.up(29)
        self.assertEqual(desk.d['TrainBrake'],.3)
        self.assertEqual(normalized(desk.p,desk.d)['brake'],0)

    def test_pick_and_release(self):
        desk=self.desk
        desk.down(4)
        desk.up(4)
        desk.down(9)
        desk.up(9)
        self.assertEqual(desk.p['short'],'SNG 3')
        desk.switch('doors_l',True)
        desk.switch('doors_l',False)
        self.assertTrue(desk.d['doors'])
        desk.goto('licht')
        desk.down(16)
        desk.up(16)
        self.assertEqual(desk.d['TrainLights'],1)
        desk.down(17)
        desk.up(17)
        self.assertEqual(desk.d['TrainLights'],0)
        desk.switch('emergency',True)
        self.assertEqual(desk.d['TrainBrake'],1)
        desk.practice(CATALOG[0])
        self.assertFalse(desk.held or desk.pressed)

if __name__=='__main__':unittest.main()
