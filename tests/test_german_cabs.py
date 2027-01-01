"""Metadata-based German cab calibrations. No simulator or input devices."""
from unittest import TestCase
from unittest.mock import Mock, call, patch
from threading import Event

import cab
import discover
import german_cabs as gc
import handles
from controller import Control
from profiles import identify
from simulator import SimError


DLG, DRA = 'RVM_DLG_DB_BR143_C', 'RVM_DRA_DB_BR143_C'
MKN, DIESEL = 'RVM_MKN_DB_BR111_C', 'RVM_DLG_DB_BR294_C'
SHUNTERS = ('RVM_DLG_DBB_BR363_C', 'RVM_DRA_DBB_BR363_C')


def fixture(actor, side='F', **values):
    profile = identify(actor)
    normal = handles.for_cab(actor, side)
    special = handles.direction_controls(profile['short'], side, actor)
    both = {**normal, **special}
    d = {'_id': (42, actor, 'vehicle', side), '_profile': profile, 'class': actor,
         '_handles': {k: steps for k, (_, steps) in normal.items()},
         '_special': {k: steps for k, (_, steps) in special.items()},
         '_nodes': {k: node for k, (node, _) in both.items()}, 'speed': 0.,
         **{k: steps[0] for k, (_, steps) in both.items()}, **values}
    sim = Mock(snapshot=d, identity=d['_id'], confirmed=set(both), nodes=d['_nodes'],
               profile=profile, springs=set(), lamps={}, slow_sample=0., last=0.)
    sim.valid.return_value = True
    desk = next((role for role in ('PBC294', 'Valve363') if role in both), '')
    if actor==DIESEL:
        d.setdefault('Desk294',{'LeftStand':side=='L','RightStand':side=='R'})
        d.setdefault('Choice294',.5)
    sim.cab_node = sim.nodes.get(desk, '')
    sim.read.side_effect = lambda field: d[desk if field == 'at_desk' else field]
    return sim, d


class GermanCabs(TestCase):
    @patch('controller.active_game',return_value=True)
    @patch('controller.time.sleep')
    def test_ttc_146_power_preset_cannot_replay_a_stale_request(self,sleep,focus):
        for fault in ('ok','already there','lock','service','dynamic','cab','pending','timeout',
                      'emergency','focus','off','missing','displaced','still stuck'):
            with self.subTest(fault=fault):
                sim,d=fixture('RVM_TTC_BR146_C',Reverser=1,MasterKey=1,lock=False)
                ctrl=Control(sim,Mock())
                self.addCleanup(ctrl.close)
                first={'off':0,'missing':None,'displaced':.13,'already there':.19}.get(fault,.1)
                def move(n,v):
                    d[n]=first if sim.set.call_count==1 or fault=='still stuck' else v
                    if fault=='service':d['TrainBrake']=.2
                    if fault=='dynamic':d['DynamicBrake']=.2
                    if fault=='cab':d['_id']=None
                    if fault=='lock':d['lock']=True
                    if fault=='emergency':ctrl.cancel_before=10**19
                    if fault=='focus':focus.return_value=False
                sim.set.side_effect=move
                focus.return_value=True
                key=cab.build('standen',sim.profile,d)[9]
                self.assertEqual(key.action,('set','Throttle',.19))
                deadline=450_000_001 if fault=='timeout' else 120_000_000
                with patch.object(ctrl.pending,'empty',return_value=fault!='pending'), \
                        patch('controller.time.perf_counter_ns',side_effect=[0,deadline]):
                    ctrl.position(9,'Throttle',.19,d['_id'])
                times=2 if fault in ('ok','still stuck') else 1
                self.assertEqual(sim.set.call_args_list,[call('Throttle',.19)]*times)
                self.assertEqual('Throttle' in ctrl.targets,fault in ('ok','already there'))

    @patch('controller.active_game',return_value=True)
    @patch('controller.time.sleep')
    def test_111_reverser_requires_confirmation_without_a_second_throw(self,delay,focus):
        for side in ('F','B'):
            for start,goal,index in ((.66,1.,16),(1.,.66,17)):
                sim,d=fixture(MKN,side,MasterKey=1,Reverser=start,TapChanger=0)
                ctrl=Control(sim,Mock())
                self.addCleanup(ctrl.close)
                action=cab.build('rijden',sim.profile,d)[index].action
                self.assertEqual(action,('set','Reverser',goal))
                ctrl.perform(index,action,d['_id'])
                sim.set.assert_called_once_with('Reverser',goal)
                ctrl.notice.assert_called_once_with(index,'Controleer')
                self.assertNotIn('Reverser',ctrl.targets)
                ctrl.notice.reset_mock()
                sim.set.side_effect=d.__setitem__
                ctrl.perform(index,action,d['_id'])
                ctrl.notice.assert_not_called()
                self.assertEqual(ctrl.targets['Reverser'][:2],(d['_id'],goal))

    def test_left_and_right_wipers_use_separate_switches(self):
        for actor in (DLG,DRA,MKN):
            for side in ('F','B'):
                sim,d=fixture(actor,side)
                from protection import for_cab, wiper_labels
                p=sim.profile
                controls=for_cab(actor,side)
                roles=('WiperLeft','Wipers') if actor==MKN else ('Wipers','WiperRight')
                for role,suffix in zip(roles,'LR'):
                    node,levels=controls[role]
                    self.assertEqual(node,('WiperSwitch_' if actor==MKN else 'Wiper_')+side+suffix)
                    d['_special'][role]=levels
                    d[role]=0.
                for ix,role in enumerate(roles,8):
                    for j,position in enumerate(controls[role][1]):
                        d[role]=position
                        key=cab.build('cabine',p,d)[ix]
                        self.assertEqual(key.action,('step',role,controls[role][1],1,True))
                        self.assertEqual(key.detail,wiper_labels(p['short'])[j])
                self.assertEqual(cab.build('rijden',p,d)[13].action[1],'Wipers')

    @patch('controller.active_game',return_value=True)
    @patch('controller.time.sleep')
    def test_selector_off_from_a_speed_target(self,delay,focus):
        for actor,mid in ((DLG,.05),(DLG,.075),(DRA,.1)):
            sim,d=fixture(actor)
            d['Throttle']=d['_handles']['Throttle'][2]
            ctrl=Control(sim,Mock())
            self.addCleanup(ctrl.close)
            for first,writes in ((mid,2),(0.,1),(.15,1),(.04,1)):
                sim.read.side_effect=[first,0.]
                sim.set.reset_mock()
                ctrl.position(26,'Throttle',0.,d['_id'])
                self.assertEqual(sim.set.call_args_list,[call('Throttle',0.)]*writes)
            sim.set.reset_mock()
            sim.read.side_effect=[mid]
            ctrl.position(26,'Throttle',0.,('different',))
            self.assertEqual(sim.set.call_args_list,[call('Throttle',0.)])

    @patch('controller.active_game',return_value=True)
    @patch('controller.time.sleep')
    def test_driver_brake_continues_only_after_progress(self, delay, focus):
        for actor in (DLG,DRA,MKN):
            sim,d=fixture(actor)
            levels=d['_handles']['TrainBrake']
            ctrl=Control(sim,Mock())
            self.addCleanup(ctrl.close)
            for start,goal,positions,ok in (
                    (levels[-1],levels[0],levels[-2::-1],True),
                    (levels[0],levels[-1],levels[1:],True),
                    (levels[-1],levels[0],[levels[-2],levels[0]],True),
                    (levels[-1],levels[0],[levels[-2],levels[-2]],False),
                    (levels[-1],levels[0],[levels[-2],levels[-1]],False),
                    (levels[-1],levels[0],[1.],False),
                    (levels[-1],levels[0],[.2],False),
                    (levels[-1],levels[0],[None],False)):
                d['TrainBrake']=start
                readings=iter(positions)
                sim.read.side_effect=lambda field:0. if field=='ValveDemand' else next(readings)
                sim.set.reset_mock()
                ctrl.position(29,'TrainBrake',goal,d['_id'])
                self.assertEqual('TrainBrake' in ctrl.targets,ok)
                self.assertEqual(sim.set.call_args_list,[call('TrainBrake',goal)]*len(positions))
            sim.set.reset_mock()
            sim.read.side_effect=[levels[-2]]
            ctrl.position(29,'TrainBrake',levels[0],('changed',))
            sim.set.assert_called_once_with('TrainBrake',levels[0])

    @patch('controller.active_game',return_value=True)
    @patch('controller.time.sleep')
    def test_111_rechecks_brake_valve_only_in_running(self, delay, focus):
        sim,d=fixture(MKN, TrainBrake=.8)
        ctrl=Control(sim,Mock())
        self.addCleanup(ctrl.close)
        for reads, count, ok in (
            ([.1,0],1,True),
            ([.1,.6,.1,.1,0],2,True),
            ([.1,.2,.1,.1,.2],2,False),
            ([.1,.2,.1,.3,0],2,False),
            ([.1,.2,.3],1,False),
            ([.1,1.],1,False),
            ([.1,None],1,False),
            ([.1,float('nan')],1,False),
            ([.1,SimError('missing')],1,False)):
            with self.subTest(readings=reads):
                sim.read.side_effect=reads
                sim.set.reset_mock()
                ctrl.notice.reset_mock()
                ctrl.position(29,'TrainBrake',.1,d['_id'])
                self.assertEqual('TrainBrake' in ctrl.targets,ok)
                self.assertEqual(sim.set.call_args_list,
                                 [call('TrainBrake',.1),call('TrainBrake',.105)][:count])
                self.assertEqual(ctrl.notice.called,not ok)
        for changed, focused in ((True,True),(False,False)):
            focus.return_value=focused
            sim.read.side_effect=[.1,.2,.1]
            sim.set.reset_mock()
            ctrl.position(29,'TrainBrake',.1,('changed',) if changed else d['_id'])
            sim.set.assert_called_once_with('TrainBrake',.1)

    def test_selectors_are_model_specific(self):
        for actor, node, on, reverse, brake in (
                (DLG, 'SpeedSelector_', .075, (-1, 0, 1), .75),
                (DRA, 'CruiseControl_', .1, (0, .5, 1), .8)):
            for side in 'FB':
                _, d = fixture(actor, side, Throttle=on)
                self.assertEqual(d['_nodes']['Throttle'], node + side)
                self.assertEqual(d['_handles']['TrainBrake'][-1], brake)
                self.assertEqual(d['_special']['Reverser'], reverse)
                self.assertEqual(d['_nodes']['BrakeCutIn'], 'BrakeKey_' + side)
                steps = d['_handles']['Throttle']
                self.assertEqual(steps[:2], (0., on))
                self.assertEqual(steps[-1], 1.)
                self.assertEqual([round((x-on)*120/(1-on)) for x in steps[2:]], list(range(10,121,10)))
                row = cab.build('standen', d['_profile'], d)[8:16]
                self.assertEqual([k.detail for k in row], ['Uit', 'Aan', '10 km/h', '20 km/h',
                                                          '40 km/h', '60 km/h', '90 km/h', '120 km/h'])
                self.assertEqual(cab.drive(d['_profile'], d)[1].action, ('step','Throttle',steps,1,False))
                self.assertTrue(row[1].active)
        self.assertEqual(gc.for_cab(DLG+'_123','B'), gc.for_cab(DLG, 'B'))
        self.assertFalse(gc.for_cab(DRA, ''))
        self.assertFalse(gc.direction_controls('BR 111', 'F', DRA))

    def test_run_up_requires_key_and_direction(self):
        sim, d = fixture(MKN, 'B', TapChanger=.3, Reverser=.66)
        self.assertEqual(gc.power_reference(d), ('TapChanger', (0., .2, .3, .4)))
        self.assertEqual(d['_nodes']['TapChanger'], 'Throttle_B')
        self.assertEqual(d['_special']['Reverser'], (0., .66, 1., .33))
        self.assertFalse(cab.axis_action(d['_profile'], d, 'power', .4))
        row = cab.build('standen', d['_profile'], d)[8:12]
        self.assertEqual([k.action for k in row], [('set','TapChanger',0.), ('hold','TapChanger',.2,.3),
                                                  ('set','TapChanger',.3), ('hold','TapChanger',.4,.3)])
        up = row[3].action
        self.assertEqual(gc.check_action(sim, up), 'Sleutel')
        d['MasterKey'] = 1
        self.assertEqual(gc.check_action(sim, up), 'Richting')
        for direction in (0., 1.):
            d['Reverser'] = direction
            self.assertFalse(gc.check_action(sim, up))
        self.assertTrue(gc.check_action(sim, ('hold', 'TapChanger', .4, .4)))
        sim.read.side_effect = lambda name: .4
        self.assertTrue(gc.check_action(sim, up))
        self.assertFalse(gc.check_action(sim, row[0].action))
        sim.read.side_effect = SimError('offline')
        self.assertTrue(gc.check_action(sim, up))

    def test_invalid_selector(self):
        _, d = fixture(DLG)
        self.assertFalse(gc.invalid_selector(d))
        for value in (float('nan'), float('inf'), -1., 1.5, 'zero', None, False):
            bad = dict(d, Throttle=value)
            self.assertTrue(gc.invalid_selector(bad))
            self.assertFalse(gc.power_keys(bad))
        self.assertTrue(gc.invalid_selector(dict(d, _nodes={'Throttle':'SpeedSelector_B'})))
        self.assertFalse(gc.invalid_selector(dict(d, _handles={})))
        self.assertFalse(gc.invalid_selector(dict(d, _id=None, demo=True)))

    def test_unsupported_states_use_normal_keys(self):
        for value in (float('nan'), .51, 1., .34, None):
            _, d = fixture(MKN, TapChanger=value)
            self.assertFalse(gc.notch_keys(d))
            self.assertEqual(cab.drive(d['_profile'], d)[1].action, ('key','A'))
        for field, value in (('demo', True), ('_id', None), ('_nodes', {}), ('class', DRA)):
            _, d = fixture(MKN)
            d[field] = value
            self.assertFalse(gc.notch_keys(d))

    def test_shunter_side_requires_two_unique_controls(self):
        for actor in (*SHUNTERS, DIESEL):
            stem, other = (('PBC', 'BrakeSelection') if actor == DIESEL
                           else ('DriversBrakeValve', 'Reverser'))
            for side, opposite in (('L', 'R'), ('R', 'L')):
                anchor = stem + '_' + side
                names = [anchor, other + '_' + side]
                self.assertEqual(gc.shunter_desk(actor, names), (side, anchor))
                request = Mock(return_value={'Nodes':[{'NodeName':n} for n in names]})
                self.assertEqual(discover.shunter_desk(request, actor), (side, anchor))
                request.assert_called_once_with('list/DriverInput', verb='GET', timeout=.45)
                for bad in ([anchor], names+[other+'_'+opposite]):
                    self.assertEqual(gc.shunter_desk(actor, bad), ('', ''))
                self.assertFalse(gc.for_cab(actor, side))
                self.assertFalse(gc.direction_controls(identify(actor)['short'], 'F', actor))

    def test_relative_shunter_controller_requires_explicit_release(self):
        sim, d = fixture(DIESEL, 'L', PBC294=-.5)
        row = cab.build('standen', d['_profile'], d)
        self.assertEqual(row[8].action[0], 'key')
        self.assertEqual(row[11].action, ('hold', 'PBC294', -1., -.5))
        self.assertEqual(gc.check_action(sim, row[14].action), 'Rem los')
        self.assertEqual(gc.check_action(sim, row[15].action), 'Hold')
        self.assertFalse(gc.check_action(sim, row[13].action))
        d['PBC294'] = 0.
        self.assertFalse(gc.check_action(sim, row[14].action))
        d['PBC294'] = .5
        self.assertFalse(gc.check_action(sim, row[15].action))
        sim.cab_node = 'PBC_R'
        self.assertEqual(gc.check_action(sim, row[15].action), 'Geen cabine')
        sim.cab_node = 'PBC_L'
        sim.valid.side_effect = [True, False]
        self.assertTrue(gc.check_action(sim, row[15].action))
        sim.identity = None
        sim.valid.side_effect = None
        self.assertTrue(gc.check_action(sim, row[15].action))

    def test_294_occupied_table_and_active_table_are_independent(self):
        for side in ('L','R'):
            vacant={'LeftStand':False,'RightStand':False}
            live={'LeftStand':side=='L','RightStand':side=='R'}
            other={'LeftStand':side=='R','RightStand':side=='L'}
            sim,d=fixture(DIESEL,side,PBC294=0.,hand=1.,Desk294=vacant,Choice294=.5)
            row=gc.notch_keys(d)
            unlock=('hold','Panel294',1,0)
            self.assertEqual(row[19].action,unlock)
            self.assertFalse(gc.check_action(sim,unlock))
            self.assertEqual(gc.check_action(sim,row[14].action),'Paneel')
            self.assertNotIn(20,row)
            d['speed']=.05
            self.assertEqual(gc.check_action(sim,unlock),'Sta stil')
            d.update(speed=0.,hand=0.,BrakeCylinder1=.2)
            self.assertEqual(gc.check_action(sim,unlock),'Rem')
            d.update(Desk294=live,BrakeCylinder1=2.)
            row=gc.notch_keys(d)
            self.assertFalse(row[19].action)
            for idx,goal in ((20,0),(21,1)):
                self.assertEqual(row[idx].action,('hold','Choice294',goal,.5))
                self.assertFalse(gc.check_action(sim,row[idx].action))
            for bad in (other,{'LeftStand':True,'RightStand':True},None,
                        {'LeftStand':0,'RightStand':1}):
                d['Desk294']=bad
                self.assertFalse(gc.notch_keys(d)[19].action)
                self.assertNotIn(20,gc.notch_keys(d))
                self.assertTrue(gc.check_action(sim,row[14].action))

    def test_294_real_brake_selection_and_direction_override_proxy(self):
        from simulator import pressure_fields
        pipes=pressure_fields(DIESEL)
        self.assertIn('MainReservoir.Pressure_BAR_G',pipes['MR'][0])
        self.assertIn('AirPipe (BP).Pressure_BAR_G',pipes['BP'][0])
        self.assertIn('BrakeCylinder.Pressure_BAR_G',pipes['BrakeCylinder1'][0])
        sim,d=fixture(DIESEL,'R',hand=1.,MR=9.,BrakeCylinder1=3.65,PBC294=0.,
                      Direction294={'Direction':-1,'IsActive':True},BrakeMode294=0)
        row=cab.build('standen',d['_profile'],d)
        self.assertTrue(row[20].active)
        self.assertFalse(row[21].active)
        self.assertEqual(row[22].action,('set','Air294',.5))
        self.assertFalse(gc.check_action(sim,row[22].action))
        self.assertTrue(gc.check_action(sim,('set','Air294',0)))
        self.assertTrue(cab.build('rijden',d['_profile'],d)[18].active)
        d.update(BrakeMode294=1,Direction294={'Direction':1,'IsActive':True})
        self.assertTrue(gc.notch_keys(d)[21].active)
        self.assertTrue(cab.build('rijden',d['_profile'],d)[16].active)
        d['Direction294']['IsActive']=False
        self.assertFalse(cab.build('rijden',d['_profile'],d)[16].active)
        for field,value in (('MR',5.),('hand',0.),('BrakeCylinder1',.7),
                            ('speed',.2),('PBC294',.5)):
            previous=d[field]
            d[field]=value
            self.assertTrue(gc.check_action(sim,row[22].action))
            d[field]=previous

    def test_363_measured_power_direction_and_desk(self):
        for actor in SHUNTERS:
            for side in 'LR':
                sim, d = fixture(actor, side, Valve363=.41, Loco363=0., Reverser363=.5, hand=0.,
                                 BrakeCylinder1=3.6, Direction363={'Direction':1,'IsActive':True}, Desk363=False)
                self.assertEqual(gc.power_reference(d), ('Power363', (0., .33, .67, 1.)))
                self.assertEqual([k.action for k in gc.power_keys(d)],
                                 [('hold','Power363',.33,.67), ('hold','Power363',1.,.67), ('set','Power363',0.)])
                row = gc.notch_keys(d)
                self.assertEqual({i:k.action for i,k in row.items()}, {
                    8:('set','Power363',0.), 9:('hold','Power363',.33,.67), 10:('set','Power363',.67),
                    11:('hold','Power363',1.,.67), 12:('hold','Panel363',1,0),
                    13:('hold','Reverser363',1.,.5), 14:('hold','Reverser363',0.,.5),
                    19:('set','Valve363',.25), 20:('set','Valve363',.57), 21:('set','Valve363',.73),
                    22:('hold','Loco363',-1.,0.), 23:('hold','Loco363',1.,0.)})
                self.assertTrue(row[13].active)
                self.assertFalse(row[14].active)
                for i,key in row.items():
                    # The reverser does nothing until this desk is switched on.
                    self.assertEqual(gc.check_action(sim, key.action), 'Paneel' if i in (13,14) else '')
                d['Desk363'] = True
                on = gc.notch_keys(d)[12]
                self.assertTrue(on.active)
                self.assertEqual(on.action, ())
                self.assertTrue(gc.check_action(sim, row[12].action))
                for i in (13,14):self.assertFalse(gc.check_action(sim, row[i].action))
                self.assertTrue(gc.check_action(sim, ('set','Valve363',1.)))
                self.assertTrue(gc.check_action(sim, ('hold','Power363',1.,1.)))
                for index, field, value, notice in (
                        (12,'speed',.2,'Sta stil'), (13,'speed',.2,'Sta stil'), (14,'Power363',.67,'Eerst nul'),
                        (12,'Power363',.67,'Eerst nul'), (12,'BrakeCylinder1',.3,'Rem'),
                        (11,'Direction363',{'Direction':0,'IsActive':True},'Richting'),
                        (11,'Direction363',None,'Richting')):
                    with self.subTest(actor=actor,side=side,index=index,field=field):
                        previous = d[field]
                        d[field] = value
                        d['Desk363'] = index!=12
                        self.assertEqual(gc.check_action(sim, row[index].action), notice)
                        d['Desk363'] = True
                        d[field] = previous
                sim.confirmed.discard('Power363')
                self.assertEqual(gc.check_action(sim, row[13].action), 'Eerst nul')
                sim.confirmed.add('Power363')
                d['Valve363'] = 1.
                self.assertTrue(gc.check_action(sim, row[20].action))
                # Without usable throttle feedback the original keys remain.
                d.update(Valve363=.41, Power363=.5)
                self.assertIsNone(gc.power_keys(d))
                self.assertEqual(sorted(gc.notch_keys(d)), [19,20,21])

    @patch('controller.active_game',return_value=True)
    @patch('controller.time.sleep')
    def test_ice3m_power_preset_passes_min_only_with_the_brake_released(self,sleep,focus):
        for fault,times in (('',2),('brake',1),('lock',1),('focus',1),('cab',1),('direct',1)):
            with self.subTest(fault=fault):
                sim,d=fixture('RVM_KAH_DB_ICE3M_EndCar-0_C','F',Reverser=1,lock=False,Throttle=0.,TrainBrake=0.)
                vehicle=d['_id']
                ctrl=Control(sim,Mock())
                self.addCleanup(ctrl.close)
                focus.return_value=True
                def move(name,value):
                    d[name]=.1 if sim.set.call_count==1 and fault!='direct' else value
                    if fault=='brake':d['TrainBrake']=.27
                    if fault=='lock':d['lock']=True
                    if fault=='focus':focus.return_value=False
                    if fault=='cab':d['_id']=None
                sim.set.side_effect=move
                with patch.object(ctrl.pending,'empty',return_value=True):
                    ctrl.position(10,'Throttle',.28,vehicle)
                self.assertEqual(sim.set.call_args_list,[call('Throttle',.28)]*times)
                self.assertEqual(d['Throttle'],.28 if fault in ('','direct') else .1)

    @patch('controller.active_game',return_value=True)
    @patch('controller.time.sleep')
    def test_363_brake_valve_walks_every_detent(self,sleep,focus):
        gates=[.25,.41,.57,.73]
        for start,goal,fault,times in ((.25,.73,'',3),(.41,.73,'',2),(.57,.73,'',1),(.73,.25,'',3),
                (.25,.57,'',2),(.25,.73,'stuck',1),(.25,.73,'focus',1),(.25,.73,'cab',1),
                (.25,.73,'emergency',1),(.25,.73,'unknown',1)):
            with self.subTest(start=start,goal=goal,fault=fault):
                sim,d=fixture(SHUNTERS[1],'R',Valve363=start,Reverser363=.5)
                vehicle=d['_id']
                ctrl=Control(sim,Mock())
                self.addCleanup(ctrl.close)
                focus.return_value=True
                def move(name,value):
                    at=gates.index(d[name])
                    if fault!='stuck':d[name]=gates[at+(1 if value>d[name] else -1)]
                    if fault=='unknown':d[name]=.5
                    if fault=='focus':focus.return_value=False
                    if fault=='cab':d['_id']=None
                    if fault=='emergency':ctrl.cancel_before=10**19
                sim.set.side_effect=move
                with patch.object(ctrl,'notice') as notice:
                    ctrl.position(21,'Valve363',goal,vehicle)
                self.assertEqual(sim.set.call_args_list,[call('Valve363',goal)]*times)
                self.assertEqual(notice.called,fault in ('stuck','unknown'))
                if not fault:self.assertEqual(d['Valve363'],goal)

    @patch('controller.active_game',return_value=True)
    @patch('controller.time.sleep')
    def test_363_power_lever_passes_every_detent(self,sleep,focus):
        gates=[0.,.33,.67,1.]
        def load(start,**values):
            sim,d=fixture(SHUNTERS[1],'R',Power363=start,Valve363=.25,Reverser363=.5,
                          Direction363={'Direction':1,'IsActive':True},**values)
            def move(name,value,prop='InputValue'):
                if prop=='InputValue' and name=='Power363':
                    at=gates.index(d[name])
                    d[name]=gates[at+(value>d[name])-(value<d[name])]
            sim.set.side_effect=move
            sim.springs={'Power363'}
            ctrl=Control(sim,Mock())
            self.addCleanup(ctrl.close)
            return sim,d,ctrl
        for start,goal in ((0.,.67),(.67,0.),(.33,0.)):
            sim,d,ctrl=load(start)
            ctrl.perform(8,('set','Power363',goal),d['_id'])
            self.assertEqual(d['Power363'],goal)
        for start in (0.,.33,.67):
            sim,d,ctrl=load(start)
            ctrl.perform(25,('hold','Power363',1.,.67),d['_id'])
            self.assertEqual(d['Power363'],1.)
            ctrl.release(25)
            self.assertEqual(d['Power363'],.67)
        # The emergency key must bring a held run up all the way to zero.
        sim,d,ctrl=load(.67)
        ctrl.perform(25,('hold','Power363',1.,.67),d['_id'])
        with patch('controller.tap') as tap:ctrl.perform(31,('emergency',),d['_id'])
        tap.assert_called_once_with('BACKSPACE')
        self.assertEqual(d['Power363'],0.)
        self.assertFalse(ctrl.active)
        # No direction selected: no traction at all.
        sim,d,ctrl=load(0.)
        d['Direction363']={'Direction':0,'IsActive':True}
        ctrl.perform(25,('hold','Power363',1.,.67),d['_id'])
        self.assertEqual(d['Power363'],0.)

    def test_363_emergency_takes_run_up_to_zero(self):
        active = {1: ('Power363', .67, 'seat'), 2: ('Reverser363', .5, 'seat')}
        gc.cancel_hold(active, ('emergency',))
        self.assertEqual(active, {1: ('Power363', 0., 'seat'), 2: ('Reverser363', .5, 'seat')})
        gc.cancel_hold(active, ('set','Power363',0.))
        self.assertEqual(active, {2: ('Reverser363', .5, 'seat')})

    def test_driver_input_seat_change_before_the_next_dashboard_frame(self):
        from simulator import Sim
        from tests.test_switch import FakeTSW
        api = FakeTSW()
        api.load(DIESEL, 'offline', 'R')
        api.positions = {'PBC_R':.5, 'PBC_L':.5, 'BrakeSelection_R':.5, 'BrakeSelection_L':.5}
        original=api.values
        api.values=lambda path: ({'LeftStand':False,'RightStand':True}
                                 if path.endswith('.Function.GetActiveControlStand')
                                 else original(path))
        with patch('simulator.key_path', return_value=Mock(read_text=lambda **kw:'')):
            sim = Sim()
        sim._request = api
        try:
            for _ in range(40):
                sim._poll()
                if sim.valid() and not sim.pending_checks and sim.slow_sample:
                    sim._poll()
                    break
            action = gc.notch_keys(sim.snapshot)[15].action
            self.assertFalse(gc.check_action(sim, action))
            api.cab = 'L'
            self.assertTrue(gc.check_action(sim, action))
            self.assertFalse(api.patches)
        finally:
            sim.close()

    def test_off_and_emergency_supersede_run_up(self):
        active = {1: ('TapChanger', .3, 'seat'), 2: ('PBC294', -.5, 'seat')}
        gc.cancel_hold(active, ('emergency',))
        self.assertEqual(active[1][1], 0.)
        self.assertEqual(active[2][1], -.5)
        gc.cancel_hold(active, ('set','TapChanger',0.))
        self.assertEqual(set(active), {2})


class CabCommands(TestCase):
    def setUp(self):
        # No worker or Windows calls. Invoke the normal dispatch path synchronously.
        self.ctrl = Control.__new__(Control)
        self.ctrl.keys = {}
        self.ctrl.active, self.ctrl.targets = {}, {}
        self.ctrl.stopping, self.ctrl.cancel_before = False, 0
        self.ctrl.notice = Mock()
        focus = patch('controller.active_game', return_value=True)
        tap = patch('controller.tap', return_value=True)
        self.focus, self.tap = focus.start(), tap.start()
        self.addCleanup(focus.stop)
        self.addCleanup(tap.stop)

    def load(self, actor, side='F', **values):
        self.ctrl.sim, self.d = fixture(actor, side, **values)
        return self.ctrl.sim

    def press(self, page, index):
        key = cab.build(page, self.d['_profile'], self.d)[index]
        self.assertIn(key.action[0], ('set','step','hold','emergency'))
        self.ctrl.perform(index, key.action, self.d['_id'])

    def test_press_and_release_both_directions(self):
        for actor, side, channel, start, index, down, rest in (
                (MKN, 'F', 'TapChanger', .3, 25, .4, .3),
                (MKN, 'B', 'TapChanger', .3, 24, .2, .3),
                (DIESEL, 'L', 'PBC294', .5, 15, 1., .5),
                (DIESEL, 'R', 'PBC294', -.5, 11, -1., -.5)):
            sim = self.load(actor, side, MasterKey=1, Reverser=1, **{channel:start})
            self.press('standen', index)
            self.ctrl.release(index)
            self.ctrl.release(index)
            self.assertEqual(sim.set.call_args_list, [call(channel, down), call(channel, rest)])
        self.tap.assert_not_called()
        self.ctrl.notice.assert_not_called()

    def test_return_error_leaves_worker_available_for_braking(self):
        sim = self.load(MKN, MasterKey=1, Reverser=1, TapChanger=.3)
        braked=Event()
        def apply(name, value):
            if name=='TapChanger':
                raise RuntimeError('Test interrupted rocker')
            self.d[name]=value
            if name=='TrainBrake' and value==.8:
                braked.set()
        sim.set.side_effect=apply
        ctrl=Control(sim,Mock())
        self.addCleanup(ctrl.close)
        with patch('controller.logging.exception') as err:
            ctrl.queue(25, ('hold','TapChanger',.4,.3))
            ctrl.queue(25, ('up',))
            ctrl.queue(29, ('set','TrainBrake',.8))
            self.assertTrue(braked.wait(2.))
            self.assertEqual(err.call_count,2)
        self.assertTrue(ctrl.worker.is_alive())
        self.assertIn(call(25,'Controleer'),ctrl.notice.call_args_list)

    def test_late_release_never_overrides_off_or_writes_to_another_cab(self):
        for op in ('off','emergency','other'):
            sim = self.load(MKN, MasterKey=1, Reverser=1, TapChanger=.3)
            self.press('rijden', 25)
            self.press('standen', 9)
            if op == 'other':
                sim.snapshot = dict(self.d, _id=None)
            else:
                self.press('rijden', 26 if op == 'off' else 31)
            self.ctrl.release(25)
            self.ctrl.release(9)
            expected = [.4] if op == 'other' else [.4, 0.]
            self.assertEqual(sim.set.call_args_list, [call('TapChanger', n) for n in expected])
        self.tap.assert_called_once_with('BACKSPACE')

    def test_explicit_294_hold_ends_the_old_interaction(self):
        sim=self.load(DIESEL,'R',PBC294=-.5)
        sim.springs={'PBC294'}
        self.press('standen',11)
        self.d['PBC294']=-1.
        self.press('standen',12)
        self.ctrl.release(11)
        self.assertEqual(sim.set.call_args_list,[
            call('PBC294',1,'Interacting'),call('PBC294',-1.),
            call('PBC294',-.5),call('PBC294',0,'Interacting')])

    def test_294_engine_and_lock_are_independent_user_actions(self):
        sim=self.load(DIESEL,'R',PBC294=-.5,Engine294=False,hand=1.,lock=True)
        sim.springs={'Start294'}
        self.press('standen',23)
        self.ctrl.release(23)
        self.assertEqual(sim.set.call_args_list,[
            call('Start294',1,'Interacting'),call('Start294',1),
            call('Start294',.666),call('Start294',0,'Interacting')])
        self.d['Engine294']=True
        self.assertFalse(gc.notch_keys(self.d)[23].action)
        sim.set.reset_mock()
        self.press('standen',10)
        self.ctrl.release(10)
        self.assertEqual(sim.set.call_args_list,[call('Reset294',1),call('Reset294',.5)])
        stale=gc.notch_keys(self.d)[10].action
        for state in (False,None):
            self.d['lock']=state
            sim.set.reset_mock()
            self.assertFalse(gc.notch_keys(self.d)[10].action)
            self.ctrl.perform(10,stale,self.d['_id'])
            sim.set.assert_not_called()

    def test_stale_and_unconfirmed_commands(self):
        sim = self.load(MKN, MasterKey=1, Reverser=1, TapChanger=.3)
        self.focus.return_value = False
        self.press('rijden', 25)
        self.focus.return_value = True
        sim.read.side_effect = lambda name: float('nan')
        self.press('rijden', 25)
        self.press('rijden', 26)
        sim.read.side_effect = self.d.__getitem__
        sim.confirmed.discard('TapChanger')
        self.press('rijden', 25)
        self.ctrl.notice.assert_called_with(25, 'Geen cabine')
        sim.set.assert_not_called()
        self.assertFalse(self.ctrl.active)

    def test_brake_key_requires_actual_full_service_and_zero(self):
        for actor, full, channel in ((DLG, .75, 'Throttle'), (DRA, .8, 'Throttle'), (MKN, .8, 'TapChanger')):
            sim = self.load(actor, TrainBrake=.3)
            self.press('opstart', 16)
            self.ctrl.notice.assert_called_with(16, 'Max. rem')
            self.d.update(TrainBrake=full, **{channel:.3})
            self.press('opstart', 16)
            self.ctrl.notice.assert_called_with(16, 'Eerst nul')
            self.d[channel] = 0.
            self.press('opstart', 16)
            sim.set.assert_called_once_with('BrakeCutIn', 1)

    def test_bad_speed_feedback_disables_both_axis_and_previous_button(self):
        sim = self.load(DRA)
        p = self.d['_profile']
        previous = cab.build('standen', p, self.d)[10].action
        step = cab.build('rijden', p, self.d)[25].action
        self.assertEqual(previous, ('set','Throttle',.175))
        for value in (float('nan'), 1.4, None, 'invalid'):
            self.d['Throttle'] = value
            self.assertFalse(cab.axis_action(p, self.d, 'power', .5))
            self.assertFalse(cab.build('rijden', p, self.d)[25].action)
            self.ctrl.perform(10, previous, self.d['_id'])
            self.ctrl.notice.assert_called_with(10, 'Geen stand')
            self.ctrl.perform(25, step, self.d['_id'])
            self.ctrl.notice.assert_called_with(25, 'Geen stand')
        sim.set.assert_not_called()
