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

    def test_inverse_isolator_uses_the_cab_polarity(self):
        p=next(p for p in CATALOG if p['short']=='BR 185.5')
        data={'_special':{'PZBSwitch':(1,0)},'PZBSwitch':1}
        key=build('safety',p,data)[8]
        self.assertEqual(key.action,('step','PZBSwitch',(1,0),1,True))
        self.assertEqual(key.detail,'Uit')
        data['PZBSwitch']=0
        self.assertEqual(build('safety',p,data)[8].detail,'Aan')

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

    def test_no_relative_power_commands_in_dynamic_brake_range(self):
        actor='AC4400CW_RVM_C'
        p=identify(actor)
        h=handles.for_cab(actor,'')
        d={'class':actor,'Throttle':-.2,'_handles':{name:steps for name,(_,steps) in h.items()}}
        self.assertNotIn('power',normalized(p,d))
        self.assertFalse(axis_action(p,d,'power',1))
        self.assertTrue(all(not k.action for k in build('rijden',p,d)[24:27]))
        self.assertTrue(all(not k.action for k in build('standen',p,d)[8:16]))
        d.pop('Throttle')
        d['_handles'].pop('Throttle')
        self.assertFalse(build('rijden',p,d)[25].action)
        d['Throttle']=.2
        d['_handles']['Throttle']=h['Throttle'][1]
        self.assertEqual(axis_action(p,d,'power',0),('set','Throttle',.2))
        self.assertEqual(axis_action(p,d,'loco',0),('set','LocoBrake',.2))

    def test_sd40_shows_the_missing_reverser_handle(self):
        actor='SD40-2_RVM_C'
        p=identify(actor)
        h=handles.for_cab(actor,'')
        d={'_profile':p,'class':actor,'Throttle':0,'MasterKey':0,'_special':{'MasterKey':(0,1)},
           '_handles':{'Throttle':h['Throttle'][1]}}
        self.assertFalse(axis_action(p,d,'power',1))
        self.assertEqual(build('rijden',p,d)[25].detail,'Sleutel')
        d['MasterKey']=1
        self.assertEqual(axis_action(p,d,'power',.125),('set','Throttle',.125))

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

    def test_icm_acknowledgement_is_separate_from_isolation(self):
        desk=self.desk
        desk.switch('safety',True)
        desk.switch('safety',False)
        self.assertTrue(desk.d['ATBFuse'])
        desk.switch('override',True)
        self.assertNotIn('override',desk.pressed)
        desk.switch('override',False)
        self.assertTrue(desk.d['ATBFuse'])
        desk.switch('ack',True)
        self.assertEqual(desk.d['ATBAcknowledge'],1)
        desk.switch('ack',False)
        self.assertEqual(desk.d['ATBAcknowledge'],0)
        controls=build('safety',desk.p,{'speed':0.,'ATBFuse':1.})
        self.assertFalse(controls[12].action)
        self.assertEqual(controls[10].action,('hold','ATBAcknowledge',1,0))
        self.assertEqual(controls[11].action,('hold','ATBRelease',1,0))
        self.assertEqual(controls[30].action,('key','Q'))
        self.assertEqual(build('koppelen',desk.p,{'speed':0.})[17].action,('set','ATBFuse',0))

    def test_relative_loco_only_with_live_feedback(self):
        desk=self.desk
        desk.p=next(p for p in CATALOG if p['short']=='BR 146.2')
        desk.d={'speed':0.,'_nodes':{'LocoBrake':'DirectBrake_F'}}
        cfg={'axes':{'loco':['Z',0,1]},'enabled':True}
        panel=desk.panel
        def move(z):
            panel.sample(('TSC-X',{'Z':z},set()),cfg,1.)
        with patch.object(desk,'execute') as send:
            move(0)
            move(1)
            self.assertFalse(build('techniek',desk.p,desk.d)[8].action)
            desk.d['LocoBrake']=0.
            move(0)
            send.assert_not_called()
            self.assertEqual(build('techniek',desk.p,desk.d)[8].action,('key','['))
            move(1)
            send.assert_called_once_with(85,('key',']'))
            self.assertIn('loco',panel.target)
            del desk.d['LocoBrake']
            move(1)
            self.assertNotIn('loco',panel.target)
            self.assertNotIn('loco',desk.shadow)
            desk.d['LocoBrake']=.2
            move(.2)
            self.assertEqual(send.call_count,1)
        # A reading by itself is insufficient without a discovered control.
        desk.d['_nodes'].clear()
        self.assertFalse(build('techniek',desk.p,desk.d)[9].action)

    def test_notch_labels_match_real_positions(self):
        for p in CATALOG:
            if p['icm']:continue
            for actor in p['aliases']:
                h=handles.for_cab(actor,'F')
                d={'class':actor,'_handles':{name:steps for name,(_,steps) in h.items()}}
                d.update({k:handles.neutral(actor) if k=='CombinedHandle' else v[0]
                          for k,v in d['_handles'].items()})
                row=build('standen',p,d)
                for role,offset in [('power',8),('brake',16)]:
                    if role not in ranges(p,d):continue
                    name,steps=ranges(p,d)[role]
                    keys=[k for k in row[offset:offset+8] if k.action]
                    self.assertEqual(len(keys),min(len(steps),8))
                    self.assertEqual(len({k.action for k in keys}),len(keys))
                    for k in keys:
                        self.assertEqual(k.action[:2],('set',name))
                        pos=steps.index(k.action[2])
                        if p['short'] in ('TfW 150/2','GWR 150/2','153 PRM','153 Lite','323 TTC'):
                            expected=(f'P{pos}' if pos else 'Uit') if role=='power' else (f'B{pos}' if pos else 'Los')
                        elif p['short'] in ('802 ×5','802 ×9','XC 220') and role=='power':
                            expected=f'P{pos}' if pos else 'Uit'
                        elif p['short'] in ('802 ×5','802 ×9') and role=='brake':
                            expected=('Los','Min','42%','54%','65%','77%','88%','100%')[pos]
                        elif name=='Throttle' and handles.traction_scale(p['short'],steps):
                            value=k.action[2]
                            output=(.1+(value-.15)*.9/.85 if p['short']=='ICE T' else (value-.1)/.9)
                            expected=('Uit','Min')[pos] if pos<2 else f'{output:.0%}'
                        else:
                            expected=f'{pos/(len(steps)-1):.0%}'
                        self.assertEqual(k.detail,expected)

if __name__=='__main__':unittest.main()
