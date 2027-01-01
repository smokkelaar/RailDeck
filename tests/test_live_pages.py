"""Exercise confirmed layouts through a memory-only TSW and a synthetic TSC-X."""
import unittest
from unittest.mock import Mock, patch

import handles, lamps, protection, signals_cab, simulator
from cab import PAGES, TSC_MAP, axis_action, build, fleet, ranges
from calibration import ACTIONS
from desk import Desk
from keyart import _COLORS, render
from profiles import CATALOG, GROUPS
from tests.test_switch import FakeTSW
from windows_io import SCAN


def confirmed(client, p, actor, side):
    # Even the fake /info handshake must never read a local TSW installation.
    client.filename = Mock(read_text=lambda **kw: 'offline')
    api = FakeTSW()
    api.load(actor, 'offline', side)
    if p['icm']:
        api.positions.update(dict.fromkeys(simulator.CONTROLS, 0.))
        api.positions.update(TrainBrake=.3, Reverser=.5)
        bindings = {}
    else:
        special = (simulator.SNG if p['short'] == 'SNG 3' else
                   {**protection.for_cab(actor, side), **signals_cab.for_cab(actor, side),
                    **handles.direction_controls(p['short'],side,actor)})
        bindings = {**handles.for_cab(actor, side), **lamps.for_cab(actor, side), **special}
        for role, (node, values) in bindings.items():
            api.positions[node] = (handles.neutral(actor) if role == 'CombinedHandle' else
                                   .2 if role=='ArrowHandle' else
                                   0 if role in protection.US_START or role=='USFreight' else
                                   values[-1] if role in special and not role.endswith('Switch') else
                                   lamps.rest(node) if len(values) == 1 else values[0])
        if 'ReleaseLeft' in bindings:
            prefix='Door_Passenger_' if p['short'].startswith('153') else 'PassengerDoor_'
            api.positions.update({prefix+end:0 for end in ('FL','BL','FR','BR')})
            api.door_lock=True
        if 'USCutInButton' in bindings:
            api.positions['BrakeCut-OutProxy']=1
    client._request = api
    for _ in range(40):
        client._poll()
        if client.valid() and not client.pending_checks and set(client.slow) <= client.registered:
            client._poll()
            return client.snapshot, bindings
    raise AssertionError('Mock cab did not become ready')


class LivePages(unittest.TestCase):
    def test_signal_requires_a_visible_signal_in_tsw(self):
        for train in ('ICMm 3','323 TTC','66 TTC'):
            p=next(p for p in CATALOG if p['short']==train)
            data={'_profile':p, 'speed':0}
            def indication():
                keys=build('meters',p,data)
                return keys[16].tone,keys[16].detail,keys[17].detail,keys[18].detail
            aid=dict(signalAspectClass='Clear',distanceToSignal=40000,
                     speedLimit={'value':1e25},nextSpeedLimit={'value':None})
            data['limit']=aid
            for flag in (None,False,0,'true'):
                aid['signalSeen']=flag
                self.assertEqual(indication(),('gray','–','–','–'))
            aid.update(signalSeen=True,nextSpeedLimit={'value':20})
            self.assertEqual(indication(),('green','Vrij','400 m','72 km/h'))
            aid.update(signalAspectClass='Stop',distanceToSignal=0)
            self.assertEqual(indication(),('red','Stop','–','72 km/h'))
            del aid['signalSeen']
            self.assertEqual(indication(),('gray','–','–','72 km/h'))
            data['demo']=True
            self.assertEqual(indication(),('red','Stop','–','72 km/h'))
            aid.update(signalAspectClass=None,distanceToSignal='invalid')
            self.assertEqual(indication(),('gray','–','–','72 km/h'))

    def test_sprinter_cab_buttons_match_physical_train_and_controller(self):
        for short in ('153 PRM','153 Lite','GWR 150/2','TfW 150/2'):
            p=next(p for p in CATALOG if p['short']==short)
            for side in (('L','S') if short.startswith('153') else ('',)):
                actor=p['aliases'][0]
                parts=protection.for_cab(actor,side)
                roles={k:v[1] for k,v in parts.items()}
                d={'_profile':p,'_special':roles, '_id':(7,actor,'unit',side),
                   'speed':0., **dict.fromkeys(parts,0)}
                def buttons():
                    keys=build('rijden',p,d)
                    return tuple(keys[TSC_MAP[key][1]] for key in ('doors_l','doors_r'))
                self.assertEqual(tuple(k.action for k in buttons()),(('key','Y'),('key','U')))
                d.update(DoorFL=0,DoorFR=0,DoorBL=0,DoorBR=0,DoorInterlock=True)
                self.assertEqual(tuple(k.action for k in buttons()),
                                 (('hold','ReleaseLeft',1,0),('hold','ReleaseRight',1,0)))
                for end in ('FL','BL','FR','BR'):
                    d['Door'+end]=.22
                    pair=buttons()
                    self.assertEqual([k.action for k in pair],[('hold','DoorClose',1,0)]*2)
                    left=end[1]==('R' if side=='S' else 'L')
                    self.assertEqual([k.active for k in pair],[left,not left])
                    d['Door'+end]=0
                ack=side+'_AWSAcknowledge_PushButton' if side else 'AWS_Reset_PushButton'
                self.assertEqual(parts['AWSAck'],(ack,(1,0)))
                left,right=('R','L') if side=='S' else ('L','R')
                self.assertEqual(parts['ReleaseLeft'],(f'PassDoorRelease_{left}_PushButton',(1,0)))
                self.assertEqual(parts['ReleaseRight'],(f'PassDoorRelease_{right}_PushButton',(1,0)))
                d['DoorInterlock']=False
                self.assertEqual([k.action for k in buttons()],[('hold','DoorClose',1,0)]*2)
                self.assertEqual([k.action for k in build('cabine',p,d)[16:18]],[('key','Y'),('key','U')])

    @patch('controller.active_game',return_value=True)
    def test_153_door_release_rechecks_cab_speed_and_door_positions(self, focus):
        from controller import Control
        state={'_special':{'ReleaseLeft':(1,0),'DoorClose':(1,0)},'_id':(2,'RVM_TFW_Class153_PRM_C','cab','S'),'speed':0.,
               'DoorFL':0,'DoorBL':0,'DoorFR':0,'DoorBR':0,'DoorInterlock':True}
        sim=Mock(profile={'short':'153 PRM'},snapshot=state,springs=set(),nodes={})
        sim.read.side_effect=lambda n:state[n]
        sim.valid.return_value=True
        ctrl=Control(sim,Mock())
        self.addCleanup(ctrl.close)
        press=lambda role:ctrl.perform(8,('hold',role,1,0),state['_id'])
        state['DoorBR']=1
        press('ReleaseLeft')
        sim.set.assert_not_called()
        press('DoorClose')
        sim.set.assert_called_once_with('DoorClose',1)
        ctrl.release(8)
        sim.set.reset_mock()
        state.update(DoorBR=0,speed=.08)
        press('ReleaseLeft')
        sim.set.assert_not_called()
        state['speed']=0
        state['DoorInterlock']=False
        press('ReleaseLeft')
        sim.set.assert_not_called()
        state['DoorInterlock']=True
        press('ReleaseLeft')
        sim.set.assert_called_once_with('ReleaseLeft',1)
        ctrl.release(8)
        sim.set.assert_called_with('ReleaseLeft',0)

    def test_signaller_uses_the_cab_contact_or_the_interaction_menu(self):
        for short in ('ICMm 3','XC 220'):
            p = next(p for p in CATALOG if p['short'] == short)
            client=simulator.Sim()
            self.addCleanup(client.close)
            d, _ = confirmed(client, p, p['aliases'][0], '')
            if p['icm']:
                for page, idx in [('rijden',22), ('koppelen',14), ('koppelen',22), ('safety',13)]:
                    self.assertEqual(build(page,p,d)[idx].action, ('hold','ContactSignaller',1,0))
            else:
                self.assertEqual(build('safety',p,d)[13].action, ('key','TAB'))
                self.assertEqual(build('safety',p,d)[14].action, ('hold','Buzzer',1,0))

    def test_traxx_parking_contacts_follow_valve_and_cylinder(self):
        for short in ('BR 146.2','146 TTC','BR 185.2','BR 185.5'):
            p=next(p for p in CATALOG if p['short']==short)
            for side in ('F','B'):
                client=simulator.Sim()
                self.addCleanup(client.close)
                d,_=confirmed(client,p,p['aliases'][0],side)
                self.assertIn('parkValve',client.slow)
                self.assertIn('parkForce',client.slow)
                self.assertEqual(client.nodes['ParkRelease'],'ParkingBrake_Release_'+side)
                for valve,force,details,active in (
                        (1,7325,('Vast','Druk'),(True,False)),
                        (2,0,('Druk','Los'),(False,True)),
                        (1,0,('…','…'),(False,False)),
                        (None,0,('Druk','Druk'),(False,False))):
                    d.update(parkValve=valve,parkForce=force)
                    keys=build('techniek',p,d)[12:14]
                    self.assertEqual(tuple(k.active for k in keys),active)
                    self.assertEqual(tuple(k.detail for k in keys),details)
                    self.assertEqual([k.action for k in keys],[('hold',n,1,0) for n in ('ParkApply','ParkRelease')])

    def test_sng_parking_feedback(self):
        p=next(p for p in CATALOG if p['short']=='SNG 3')
        with patch.object(simulator,'key_path',return_value=Mock()):
            client=simulator.Sim()
        self.addCleanup(client.close)
        d,_=confirmed(client,p,p['aliases'][0],'F')
        self.assertIn('parkValve',client.slow)
        self.assertIn('parkForce',client.slow)
        for valve,force,details,active in (
                (1,18064,('Vast','Druk'),(True,False)),
                (2,0,('Druk','Los'),(False,True)),
                (2,7887,('…','…'),(False,False)),
                (1,0,('…','…'),(False,False)),
                (None,0,('Druk','Druk'),(False,False)),
                (2,float('nan'),('Druk','Druk'),(False,False))):
            with self.subTest(valve=valve,force=force):
                d.update(parkValve=valve,parkForce=force)
                keys=build('sng',p,d)[16:18]
                self.assertEqual(tuple(k.active for k in keys),active)
                self.assertEqual(tuple(k.detail for k in keys),details)
                self.assertEqual([k.action for k in keys],[('hold',n,1,0) for n in ('ParkApply','ParkRelease')])

    def test_sng_parking_in_practice(self):
        desk=Desk()
        self.addCleanup(desk.close)
        desk.practice(next(p for p in CATALOG if p['short']=='SNG 3'))
        desk.goto('sng')
        for i in (16,17):
            desk.down(i)
            desk.up(i)
            self.assertTrue(desk.keys()[i].active)
            self.assertFalse(desk.keys()[33-i].active)

    def test_confirmed_pages_and_contacts(self):
        faces = set()
        for p in CATALOG:
            for actor in p['aliases']:
                for side in ('F', 'B', ''):
                    with self.subTest(actor=actor, side=side):
                        with patch.object(simulator, 'key_path', return_value=Mock(read_text=lambda **kw: '')):
                            client = simulator.Sim()
                        try:
                            d, mapped = confirmed(client, p, actor, side)
                            self.assertEqual(set(mapped), client.confirmed)
                            self.assertTrue(mapped.keys() <= d.keys(), mapped.keys() - d.keys())
                            pages = {name:build(name, p, d) for name in PAGES if name != 'fleet'}
                            if 'USCabSetup' in mapped:
                                pages['ready']=build('opstart',p,dict(d,USCabSetup=1))
                            if 'ReleaseLeft' in mapped:
                                # Closing is deliberately hidden when locked.
                                for end in ('FL','FR'):
                                    opened=dict(d,DoorInterlock=False,**{'Door'+end:1})
                                    pages['close'+end]=build('rijden',p,opened)
                            reachable = set()
                            for name, keys in pages.items():
                                self.assertEqual(len(keys), 32, name)
                                expected=(('emergency','EmergencyValve') if 'EmergencyValve' in mapped
                                          else ('emergency',))
                                self.assertEqual(keys[31].action,expected,name)
                                if len(expected)==2:reachable.add('EmergencyValve')
                                for key in keys:
                                    faces.add(key.artwork())
                                    a = key.action
                                    if not a:
                                        continue
                                    self.assertTrue(key.label)
                                    if a[0] == 'page':
                                        self.assertIn(a[1], PAGES)
                                    if a[0] == 'key':
                                        self.assertTrue(set(a[1].split('+')) <= SCAN.keys(), a)
                                    if a[0] == 'enable_atb':
                                        reachable.add('ATBFuse')
                                    if p['icm'] or a[0] not in ('set', 'step', 'hold'):
                                        continue
                                    reachable.add(a[1])
                                    self.assertIn(a[1], mapped)
                                    node, values = mapped[a[1]]
                                    self.assertEqual(d['_nodes'][a[1]], node)
                                    if a[0] == 'hold':
                                        if a[1] in ('BrakeRocker','SteamSand'):
                                            self.assertIn(a[2:], ((-1,0),(1,0)))
                                            self.assertEqual(values,(-1,0,1))
                                            continue
                                        if a[1] in ('TapChanger','PBC294'):
                                            pairs = ((.2,.3), (.4,.3)) if a[1]=='TapChanger' else ((-1,-.5),(1,.5))
                                            self.assertIn(a[2:], pairs)
                                            self.assertTrue(set(a[2:]) <= set(values), a)
                                            continue
                                        expected = values if len(values)>1 else (*values, lamps.rest(node))
                                        if a[1]=='PantoSwitch':
                                            self.assertIn(a[2:], ((1,.5),(0,.5)))
                                            continue
                                        self.assertEqual(a[2:], expected)
                                    else:
                                        targets = a[2] if a[0] == 'step' else (a[2],)
                                        self.assertTrue(set(targets) <= set(values), a)
                            if not p['icm']:
                                self.assertEqual(reachable, set(mapped))
                            self.check_tsc(p, d, pages)
                        finally:
                            client.close()
        for region in GROUPS:
            faces.update(k.artwork() for k in fleet(region, CATALOG[0]))
        for face in faces:
            self.assertIn(face[2], _COLORS)
            bitmap = render(*face)
            self.assertEqual((bitmap.mode, bitmap.size), ('RGB', (96, 96)))
            if face[0]:
                self.assertIsNotNone(bitmap.getbbox(), face)

    def test_key_states(self):
        for tone in _COLORS:
            states = [render('Test', 'train', tone, 'Stand', **options) for options in
                      ({}, {'active':True}, {'pressed':True}, {'disabled':True})]
            self.assertEqual(len({im.getpixel((0,0)) for im in states}), 4, tone)

    def check_tsc(self, p, d, pages):
        self.assertEqual(TSC_MAP.keys(), ACTIONS.keys())
        desk = Desk()
        desk.demo, desk.p, desk.d = None, p, d
        emitted = []
        desk.execute = lambda i, action: emitted.append(action)
        config = {'enabled': True, 'buttons': {str(i):role for i,role in enumerate(ACTIONS, 1)}}
        def sample(*buttons):
            desk.panel.sample(('TSC-X', {}, set(buttons)), config, 1.)
        sample()
        for i, role in enumerate(ACTIONS, 1):
            page, slot = TSC_MAP[role]
            command = pages[page][slot].action
            if role in ('doors_l', 'doors_r'):
                command = () if p['freight'] else ('key', 'Y' if role == 'doors_l' else 'U')
                if 'DoorSide' in d.get('_special',{}):
                    command=('set','DoorSide',.25 if role=='doors_l' else .75)
                elif 'ReleaseLeft' in d.get('_special',{}):
                    command=('hold','ReleaseLeft' if role=='doors_l' else 'ReleaseRight',1,0)
            elif role == 'emergency':
                command = (('emergency','EmergencyValve') if 'EmergencyValve' in d.get('_special',{})
                           else ('emergency',))
            elif role in ('forward','centre','reverse','master'):
                self.assertGreater(abs(d['speed']),.04)
                command = ()
            elif role == 'override' and p['safety'] not in ('PZB', 'AWS'):
                command = ()
            elif role == 'sand':
                command = (('hold','SteamSand',1,0) if 'SteamSand' in d.get('_special',{}) else
                           ('hold','Sander',1,0) if 'Sander' in d.get('_special',{}) else ('key', 'X'))
            elif role == 'safety' and p['safety'] == 'ATB':
                command = ('enable_atb',)
            elif role == 'lights':
                light = next((k for k in ('Sein voor','Seinen') if k in d.get('_lamps',{})), None)
                command = (('lights', 'front') if p['icm'] else
                           ('step', light, d['_lamps'][light], 1, True) if light else ('key', 'H'))
            direct = {'horn':'HornHigh', 'wiper':'Wipers', 'release':'PZBRelease',
                      'override':'PZBOverride', 'safety':'PZBSwitch',
                      'ack':{'PZB':'PZBAck', 'AWS':'AWSAck'}.get(p['safety'], 'AlertAck')}.get(role)
            if direct in d.get('_special', {}):
                self.assertEqual(command[1], direct, role)
            emitted.clear()
            sample(i)
            sample(i)
            sample()
            self.assertEqual(emitted, [command] if command else [], role)
            self.assertFalse(desk.held or desk.pressed)
        for role, (name, steps) in ranges(p, d).items():
            self.assertEqual(axis_action(p, d, role, 0), ('set', name, steps[0]))
            self.assertEqual(axis_action(p, d, role, 1), ('set', name, steps[-1]))
            emitted.clear()
            desk.panel.reset()
            cfg = {'enabled':True, 'axes':{role:['X', 1., 0.]}}
            for value in (1., 0., 0.):
                desk.panel.sample(('TSC-X', {'X':value}, set()), cfg, 1.)
            self.assertEqual(emitted, [('set', name, steps[-1])])
        if 'CombinedHandle' in d:
            braking = dict(d, CombinedHandle=d['_handles']['CombinedHandle'][0])
            self.assertFalse(axis_action(p, braking, 'power', 0))
            self.assertFalse(axis_action(p, braking, 'power', 1))


if __name__ == '__main__':
    unittest.main()
