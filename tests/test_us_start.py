"""Brake valves and power switches on MBTA and NJT trains."""
from unittest import TestCase
from unittest.mock import Mock,call,patch
import cab
from controller import Control
from profiles import CATALOG
from protection import for_cab, startup
from simulator import SimError
from tests.test_german_cabs import fixture


class USStart(TestCase):
    def setUp(self):
        self.enterContext(patch('controller.time.sleep'))
        self.focus=self.enterContext(patch('controller.active_game',return_value=True))
        self.enterContext(patch('controller.tap',side_effect=AssertionError('unexpected key')))

    def bench(self,actor,side=''):
        sim,d=fixture(actor,side,TrainBrake=.65,Throttle=0,ArrowHandle=0)
        for k,(node,levels) in for_cab(actor,side).items():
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
            short=p['short']
            freight=short in ('SD40 TTC','GP38-2','AC4400','SD40-2')
            roles=startup(short)
            if not freight and short not in ('CTC-3','Arrow III','HSP46','F40PH','NJT ML','Rotem','Palm Cloud'):
                self.assertEqual(roles,{})
                continue
            self.assertEqual(len(roles),3 if freight else {'CTC-3':3,'NJT ML':2,'Rotem':5,'Palm Cloud':5}.get(short,4))
            for actor in p['aliases']:
                sim,d,ctrl=self.bench(actor)
                if p['short']=='HSP46':d['TrainBrake']=.7
                if p['short']=='NJT ML':d['TrainBrake']=.6
                if p['short'] in ('Rotem','Palm Cloud'):d.update(TrainBrake=.45,Reverser=0)
                if freight:d['LocoBrake']=1
                if short=='AC4400':d.update(TrainBrake=.6,Throttle=.2)
                order=list(enumerate(roles,10 if freight or short=='NJT ML' else 9))
                if short in ('Rotem','Palm Cloud'):
                    order.insert(0,order.pop())
                for index,role in order:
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

    def test_freight_engine_controls_require_both_brakes_and_the_right_switch(self):
        from protection import freight_valves
        for p in CATALOG:
            short=p['short']
            if not freight_valves(short) or not startup(short):continue
            for actor in p['aliases']:
                sim,d,ctrl=self.bench(actor)
                ac=short=='AC4400'
                d.update(Throttle=.2 if ac else 0,TrainBrake=.6 if ac else .65,LocoBrake=1)
                for index,role in enumerate(('USEngineRun','USGenerator','USControl'),10):
                    action=cab.build('opstart',p,d)[index].action
                    self.assertEqual(action,('set',role,1))
                    for field,value in (('LocoBrake',.5),('LocoBrake',None),('LocoBrake',True),
                                        ('TrainBrake',.4),('speed',.05),('Throttle',.3)):
                        old=d[field]
                        d[field]=value
                        ctrl.perform(index,action,d['_id'])
                        d[field]=old
                    node=d['_nodes'][role]
                    d['_nodes'][role]='OtherContact'
                    ctrl.perform(index,action,d['_id'])
                    d['_nodes'][role]=node
                    sim.set.assert_not_called()

    def test_lead_freight_cab_never_selects_passenger_or_trail(self):
        from protection import freight_valves
        tested=set()
        for p in CATALOG:
            short=p['short']
            if short not in ('AC4400','GP38-2','SD40 TTC','SD40-2'):
                self.assertFalse(freight_valves(short))
                continue
            ac=short=='AC4400'
            for actor in p['aliases']:
                tested.add(actor)
                sim,d,ctrl=self.bench(actor)
                d.update(Throttle=.2 if ac else 0,TrainBrake=.6 if ac else .65,LocoBrake=1,USLead=1)
                if short in ('SD40-2','SD40 TTC'):d.update(USLeadMax=2,USFreightMax=2)
                for index,role,goal in ((9,'USFreight',1 if ac or short in ('SD40-2','SD40 TTC') else .5),(13,'USLead',0)):
                    key=lambda: cab.build('opstart',p,d)[index]
                    action=key().action
                    self.assertEqual(action,('set',role,goal))
                    sim.set.reset_mock()
                    for field,value in (('LocoBrake',.5),('speed',.05),('Throttle',.3),
                                        ('TrainBrake',.4),('TrainBrake',float('nan'))):
                        old=d[field]
                        d[field]=value
                        ctrl.perform(index,action,d['_id'])
                        d[field]=old
                    forbidden=1-goal if ac or role=='USLead' else d['_special'][role][-1]
                    ctrl.perform(index,('set',role,forbidden),d['_id'])
                    sim.set.assert_not_called()
                    ctrl.perform(index,action,d['_id'])
                    self.assertTrue(key().active)
                    self.assertFalse(key().action)
                    ctrl.perform(index,action,d['_id'])
                    d[role]=forbidden if role=='USFreight' and not ac else .35
                    self.assertFalse(key().action)
                    ctrl.perform(index,action,d['_id'])
                    self.assertEqual(sim.set.call_args_list,[call(role,goal)])
        self.assertEqual(len(tested),7)

    def test_sd40_does_not_assume_the_gp38_valve_scale(self):
        for actor in ('SD40-2_RVM_C','RVM_SD40-2_YN2_C','RVM_TTC_SD40-2_C'):
            sim,d,ctrl=self.bench(actor)
            d.update(Throttle=0,TrainBrake=.65,LocoBrake=1,USLead=1,USFreight=0)
            for index,role in ((9,'USFreight'),(13,'USLead')):
                key=cab.build('opstart',sim.profile,d)[index]
                for value in (None,1,.5):
                    d[role+'Max']=value
                    ctrl.perform(index,key.action,d['_id'])
                sim.set.assert_not_called()
            d['USFreight']=2
            passenger=cab.build('opstart',sim.profile,d)[9]
            self.assertEqual(passenger.detail,'Personen')
            self.assertFalse(passenger.action)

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

    def test_ctc5_selector_is_released_after_power(self):
        for speed,settles in ((0.,1),(1.,0)):
            sim,d,ctrl=self.bench('RVM_BOW_MBTA_DoubleDeckCars_CabCar_C')
            d.update(Reverser=.66,Throttle=0,speed=speed,locked=True)
            sim.set.side_effect=lambda n,v:None if n=='Reverser' and d['locked'] else d.update({n:v})
            sim.settle_power.side_effect=lambda:d.update(locked=False)
            ctrl.position(17,'Reverser',.33,d['_id'])
            self.assertEqual(sim.settle_power.call_count,settles)
            self.assertEqual(d['Reverser'],.33 if settles else .66)
            self.assertEqual(ctrl.notice.call_args_list,[] if settles else [call(17,'Controleer')])

    def hsp46(self,**values):
        sim,d,ctrl=self.bench('RVM_BOW_MBTA_HSP46_C')
        d.update({'MasterKey':1,'Reverser':.5,'DirectionEnabled':False,**values})
        def write(name,value):
            # Behaviour measured in TSW 7.
            if name=='MasterKey' and d['Reverser']==.5:
                d['DirectionEnabled']=value==0
            elif name=='Reverser':
                if d['Reverser']==.5 and not d['DirectionEnabled']:return
                d['DirectionEnabled']=d['MasterKey']==1
            d[name]=value
        sim.set.side_effect=write
        return sim,d,ctrl

    def test_hsp46_chooses_the_first_direction_with_the_handle_out(self):
        sim,d,ctrl=self.hsp46()
        for index,goal in ((16,1),(17,.5),(18,0),(16,1),(17,.5)):
            key=cab.build('rijden',sim.profile,d)[index]
            self.assertEqual(key.action,('set','Reverser',goal))
            ctrl.perform(index,key.action,d['_id'])
            self.assertEqual((d['Reverser'],d['MasterKey']),(goal,1))
            self.assertTrue(cab.build('rijden',sim.profile,d)[index].active)
        ctrl.notice.assert_not_called()
        self.assertEqual(sim.set.call_args_list,[
            call('MasterKey',0),call('Reverser',1),call('MasterKey',1),
            *(call('Reverser',v) for v in (.5,0,1,.5))])

    def test_hsp46_direction_needs_handle_idle_and_standstill(self):
        for changed,text in (({'MasterKey':0},'Sleutel'),({'Throttle':.125},'Eerst nul'),({'speed':1.},'Sta stil')):
            sim,d,ctrl=self.hsp46(**changed)
            ctrl.perform(16,('set','Reverser',1),d['_id'])
            ctrl.notice.assert_called_once_with(16,text)
            sim.set.assert_not_called()

    def test_hsp46_puts_the_handle_back_after_a_failed_selection(self):
        for fault in ('locked','lost'):
            sim,d,ctrl=self.hsp46()
            def write(name,value):
                if name=='Reverser':
                    if fault=='lost':raise SimError('lost')
                    return
                d[name]=value
            sim.set.side_effect=write
            ctrl.perform(16,('set','Reverser',1),d['_id'])
            ctrl.notice.assert_called_once_with(16,'Controleer')
            self.assertEqual((d['Reverser'],d['MasterKey']),(.5,1))

    def test_gp38_signed_notches_are_not_the_normalised_hud_positions(self):
        for actor in ('GP38-2_RVM_C','RVM_GP38-2_YN2_C'):
            sim,d,ctrl=self.bench(actor)
            d.update(MasterKey=0,Reverser=0,DirectionEnabled=False,LocoBrake=1)
            self.assertEqual(d['_special']['Reverser'],(-1,0,1))
            key=cab.build('opstart',sim.profile,d)[8]
            ctrl.perform(8,key.action,d['_id'])
            sim.set.assert_called_once_with('MasterKey',1)
            sim.set.reset_mock()
            keys=cab.build('rijden',sim.profile,d)
            self.assertTrue(keys[17].active)
            self.assertFalse(keys[18].active)
            ctrl.perform(16,keys[16].action,d['_id'])
            d['DirectionEnabled']=True
            ctrl.perform(17,('set','Reverser',.5),d['_id'])
            sim.set.assert_not_called()
            for index in (16,17,18,17):
                ctrl.perform(index,keys[index].action,d['_id'])
                self.assertTrue(cab.build('rijden',sim.profile,d)[index].active)
            self.assertEqual(sim.set.call_args_list,[call('Reverser',n) for n in (1,0,-1,0)])

    def test_tri_rail_control_switches_require_cab_setup(self):
        for actor in ('RVM_MPB_TR_RotemCars_CabCar_C','RVM_MPB_TR_RotemCars_PalmCloudCabCar_C'):
            sim,d,ctrl=self.bench(actor)
            d.update(TrainBrake=.45,Reverser=0,USCabSetup=0)
            for idx,role in enumerate(('USEngineRun','USGenerator','USControl'),10):
                key=cab.build('opstart',sim.profile,d)[idx]
                self.assertFalse(key.action)
                self.assertEqual(key.detail,'Cabine klaar')
                d['USCabSetup']=1
                sim.read.side_effect=lambda n:0 if n=='USCabSetup' else d[n]
                ctrl.perform(idx,('set',role,1),d['_id'])
                sim.set.assert_not_called()
                d['USCabSetup']=0

    def test_tri_rail_reverser_requires_live_release_and_an_inserted_handle(self):
        for actor in ('RVM_MPB_TR_RotemCars_CabCar_C','RVM_MPB_TR_RotemCars_PalmCloudCabCar_C'):
            sim,d,ctrl=self.bench(actor)
            d.update(MasterKey=1,Reverser=0,DirectionEnabled=False,TrainBrake=.45)
            cmd=cab.build('rijden',sim.profile,d)[16].action
            self.assertEqual(cmd,('set','Reverser',1))
            for enabled in (False,None,1):
                d['DirectionEnabled']=enabled
                ctrl.perform(16,cmd,d['_id'])
            d.update(MasterKey=0,DirectionEnabled=True)
            ctrl.perform(16,cmd,d['_id'])
            sim.set.assert_not_called()
            d['MasterKey']=1
            ctrl.perform(16,cmd,d['_id'])
            ctrl.perform(17,('set','Reverser',0),d['_id'])
            self.assertEqual(sim.set.call_args_list,[call('Reverser',1),call('Reverser',0)])

    def test_bell_controls_both_states_from_each_cab(self):
        for profile in CATALOG:
            if profile['region']!='US':continue
            for actor in profile['aliases']:
                for side in ('F','B'):
                    mapping=for_cab(actor,side)
                    if profile['short']=='HSP46':
                        self.assertNotIn('Bell',mapping)
                        continue
                    sim,d=fixture(actor,side)
                    node,levels=mapping['Bell']
                    d.update(Bell=0,BellState=0,BellPressed=False)
                    d['_special']['Bell']=levels
                    d['_nodes']['Bell']=node
                    sim.confirmed.add('Bell')
                    sim.springs.add('Bell')
                    def tap_bell(name,value,prop='InputValue'):
                        if prop=='Interacting':
                            if value:d['BellState']=1-d['BellState']
                            if profile['short']=='NJT ML':d['Bell']=d['BellState']
                            d['BellPressed']=bool(value)
                        else:d[name]=value
                    sim.set.side_effect=tap_bell
                    ctrl=Control(sim,Mock())
                    try:
                        for desired in (1,0):
                            button=cab.build('rijden',profile,d)[15]
                            self.assertEqual(button.action,('set','Bell',desired))
                            self.assertEqual(button.active,not desired)
                            for page,index in (('cabine',12),('techniek',15),('koppelen',12)):
                                self.assertEqual(cab.build(page,profile,d)[index].action,button.action)
                            ctrl.perform(15,button.action,d['_id'])
                            # Reusing a stale image must never toggle the bell twice.
                            ctrl.perform(15,button.action,d['_id'])
                        self.assertEqual(sim.set.call_args_list,
                                         [call('Bell',1,'Interacting'),call('Bell',0,'Interacting')]*2)
                        ctrl.notice.assert_not_called()
                    finally:
                        ctrl.close()

    def test_bell_release_retry_only_for_a_still_pressed_contact_in_the_same_cab(self):
        for scenario in ('released','pressed','other_cab','slow','missing'):
            with self.subTest(scenario=scenario):
                sim,d,ctrl=self.bench('RVM_AC4400CW_YN2_C')
                sim.springs.add('Bell')
                d.update(BellPressed=False,BellState=0,Bell=0)
                writes=[]
                def pulse(role,value,prop):
                    writes.append((value,prop))
                    if value:
                        d.update(BellPressed=True,BellState=1)
                        return
                    if len(writes)==2:
                        if scenario=='other_cab':sim.identity=(2,'other','2','F')
                        if scenario=='released':d['BellPressed']=False
                        if scenario=='missing':d['BellPressed']=None
                        if scenario=='slow':return
                        raise SimError('ConnectionAbortedError')
                    d['BellPressed']=False
                def read(role):
                    if role=='BellPressed' and scenario=='slow' and len(writes)==2:
                        old=d[role]
                        d[role]=False
                        return old
                    return d[role]
                sim.read.side_effect=read
                sim.set.side_effect=pulse
                ctrl.perform(15,('set','Bell',1),d['_id'])
                self.assertEqual(writes,[(n,'Interacting') for n in
                                          ((1,0,0) if scenario=='pressed' else (1,0))])
                if scenario in ('pressed','released','slow'):
                    ctrl.notice.assert_not_called()
                    self.assertFalse(d['BellPressed'])

    def test_bell_can_be_tried_and_reset_without_tsw(self):
        from demo import Demo
        from protection import bell
        for p in CATALOG:
            if not bell(p['short'],'F'):continue
            local=Demo(p)
            for value in (1,0,1):
                button=cab.build('rijden',p,local.snapshot)[15]
                self.assertEqual(button.action,('set','Bell',value))
                local.press(15,button.action)
                self.assertEqual(local.snapshot['Bell'],value)
            local.press(22,('setup',))
            self.assertEqual(local.snapshot['Bell'],0)

    def test_brake_valve_key_leaves_all_power_keys(self):
        sim,d,ctrl=self.bench('RVM_MRT_NJT_ALP45DP_C')
        d.update(USCutInButton=0,BrakeOut=1,PantoSwitch=.5)
        keys=cab.build('opstart',sim.profile,d)
        self.assertEqual([k.label for k in keys[9:14]],['Remkraan','Panto +','Panto –','HS +','HS –'])
        self.assertEqual(keys[10].action,('hold','PantoSwitch',1,.5))
        self.assertEqual(keys[11].action,('hold','PantoSwitch',0,.5))
        ctrl.perform(10,keys[10].action,d['_id'])
        self.assertEqual(d['PantoSwitch'],1)
        ctrl.release(10)
        self.assertEqual(d['PantoSwitch'],.5)

    def test_cab_cars_show_valve_feedback_when_the_button_springs_back(self):
        for actor,full in [('RVM_BPE_MBTA_DoubleDeckCars_CabCar_C',.65),
                           ('RVM_BOW_MBTA_DoubleDeckCars_CabCar_C',.65),
                           ('RVM_MRT_NJT_ALP45DP_C',.6),('RVM_MRT_NJT_ALP-46_C',.6),
                           ('RVM_TTC_NJT_BiLevels_CabCar_C',.6)]:
            sim,d,ctrl=self.bench(actor,'F' if 'ALP-46' in actor else '')
            d['TrainBrake']=full
            alp=sim.profile['short'] in ('ALP-45DP','ALP-46')
            if sim.profile['short']=='ALP-46':d['Throttle']=.51
            if alp:d.update(LocoBrake=1,MasterKey=1,Reverser=.666 if d.get('Throttle')==.51 else .66)
            role='USCutInButton'
            d[role]=0
            def key():return cab.build('opstart',sim.profile,d)[9]
            self.assertFalse(key().action)
            self.assertFalse(key().active)
            d['BrakeOut']=1
            cmd=key().action
            self.assertEqual(cmd,('hold',role,1,0))
            unsafe=[('Throttle',.125),('TrainBrake',.65 if full==.6 else .6),('speed',.2)]
            if alp:unsafe.extend([('LocoBrake',.1),('MasterKey',0),('Reverser',1)])
            for name,bad in unsafe:
                before=d[name]
                d[name]=bad
                ctrl.perform(9,cmd,d['_id'])
                d[name]=before
                sim.set.assert_not_called()
            ctrl.perform(9,cmd,d['_id'])
            d['BrakeOut']=0
            self.assertTrue(key().active)
            self.assertFalse(key().action)
            ctrl.release(9)
            ctrl.perform(9,cmd,d['_id'])
            self.assertEqual(sim.set.call_args_list,[call(role,1),call(role,0)])
            self.assertTrue(key().active)
