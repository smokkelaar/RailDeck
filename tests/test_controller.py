"""Input sequences observed in live cabs, with simulated TSW feedback."""
import unittest
from unittest.mock import Mock, call, patch

from controller import Control


class CabCommands(unittest.TestCase):
    def icm(self):
        from cab import build
        from profiles import CATALOG
        p=next(x for x in CATALOG if x['short']=='ICMm 3')
        self.sim.profile=p
        self.sim.snapshot.update(_profile=p,TrainBrake=.80000001,pin=False)
        action=build('rijden',p,self.sim.snapshot)[29].action
        self.assertEqual(action,('set','TrainBrake',.3))
        return action

    @patch('controller.time.sleep')
    def test_icm_release_retries_only_verified_rem_6(self,delay):
        release=self.icm()
        for readings,writes,ok in (([.8,.73500001,False,.735,.3],2,True),
                ([.8,.735,0,.735,.735],2,False),([.8,.3],1,True),
                ([.8,.73],1,False),([.735,.735],1,False),
                ([.8,.735,0,.3],1,True),([.8,.735,0,1.],1,False)):
            with self.subTest(readings=readings):
                self.sim.read.side_effect=readings
                self.sim.set.reset_mock()
                self.notice.reset_mock()
                self.ctrl.perform(29,release,42)
                self.assertEqual(self.sim.set.call_args_list,[call('TrainBrake',.3)]*writes)
                self.assertEqual('TrainBrake' in self.ctrl.targets,ok)
                if ok:self.notice.assert_not_called()
                else:self.notice.assert_called_once_with(29,'Controleer')

    def test_icm_release_excludes_steps_other_targets_and_profiles(self):
        release=self.icm()
        self.sim.last=float('inf')
        for action in (('set','TrainBrake',.4),('step','TrainBrake',(.3,.8),-1,False)):
            self.ctrl.perform(27,action,42)
        self.sim.snapshot['TrainBrake']=.735
        self.ctrl.perform(29,release,42)
        self.sim.snapshot['TrainBrake']=.8
        self.sim.profile={'short':'BR 146.2','icm':False}
        self.ctrl.perform(29,release,42)
        self.sim.read.assert_not_called()
        self.assertEqual(self.sim.set.call_args_list,[call('TrainBrake',v) for v in (.4,.3,.3,.3)])

    @patch('controller.time.sleep')
    def test_icm_release_cancel_during_final_read(self,delay):
        release=self.icm()
        for guard in ('cab','pin','emergency','focus','invalid','stop','live_pin','brake'):
            with self.subTest(guard=guard):
                self.sim.snapshot.update(_id=42,pin=False,TrainBrake=.8)
                self.focus.return_value=self.sim.valid.return_value=True
                self.ctrl.stopping=False
                self.ctrl.cancel_before=0
                self.sim.set.reset_mock()
                readings=iter([.8,.735,guard=='live_pin',.735])
                def read(name):
                    v=next(readings)
                    if name=='pin':
                        self.sim.snapshot.update(_id=43 if guard=='cab' else 42,pin=guard=='pin')
                        if guard=='brake':self.sim.snapshot['TrainBrake']=1.
                        self.ctrl.cancel_before=10**30 if guard=='emergency' else 0
                        self.focus.return_value=guard!='focus'
                        self.sim.valid.return_value=guard!='invalid'
                        self.ctrl.stopping=guard=='stop'
                    return v
                self.sim.read.side_effect=read
                self.ctrl.perform(29,release,42)
                self.sim.set.assert_called_once_with('TrainBrake',.3)
                self.assertNotIn('TrainBrake',self.ctrl.targets)

    @patch('controller.time.sleep')
    def test_icm_new_input_supersedes_release(self,delay):
        release=self.icm()
        self.sim.read.side_effect=[.8,.735,False,.735]
        delay.side_effect=lambda t:self.ctrl.queue(28,('set','TrainBrake',.8),42)
        self.ctrl.queue(29,release,42)
        self.ctrl.pending.join()
        self.assertEqual(self.sim.set.call_args_list,[call('TrainBrake',.3),call('TrainBrake',.8)])
        self.assertEqual(self.ctrl.targets['TrainBrake'][:2],(42,.8))

    def test_arrow_iii_keeps_the_selected_direction(self):
        from cab import axis_action
        from profiles import CATALOG
        import handles
        p=next(x for x in CATALOG if x['short']=='Arrow III')
        self.sim.profile=p
        d=self.sim.snapshot
        d.update(_profile=p,ArrowPlug=1,ArrowHandle=0,
                 _special={k:v[1] for k,v in handles.direction_controls(p['short'],'').items()})
        self.assertFalse(axis_action(p,d,'power',1))
        for sign in (-1,1):
            d['ArrowHandle']=.2*sign
            self.assertEqual(axis_action(p,d,'power',1),('set','ArrowHandle',sign))
            self.assertEqual(axis_action(p,d,'power',0),('set','ArrowHandle',.2*sign))
        self.sim.read.side_effect=[.2,1,-.2,1,-.2,1,0.,1]
        self.ctrl.perform(25,('set','ArrowHandle',-.8),42)
        self.ctrl.perform(16,('arrow','ArrowHandle',.2),42)
        self.sim.set.assert_not_called()
        self.ctrl.perform(17,('arrow','ArrowHandle',0),42)
        self.ctrl.perform(16,('arrow','ArrowHandle',.2),42)
        self.assertEqual(self.sim.set.call_args_list,[call('ArrowHandle',0),call('ArrowHandle',.2)])

    def test_ctc_brake_moves_through_suppression_at_rest(self):
        self.sim.profile={'short':'CTC-5','icm':False}
        self.sim.snapshot.update(TrainBrake=.85,_handles={'TrainBrake':(0,.65)})
        self.sim.read.side_effect=[.7,0.,.65]
        self.ctrl.position(16,'TrainBrake',.65,42)
        self.assertEqual(self.sim.set.call_args_list,[call('TrainBrake',.65)]*2)
        self.notice.assert_not_called()
        self.sim.read.side_effect=[.85]
        self.sim.set.reset_mock()
        self.ctrl.position(16,'TrainBrake',.65,42)
        self.sim.set.assert_called_once_with('TrainBrake',.65)
        self.notice.assert_called_once_with(16,'Controleer')

    def test_ctc_key_out_to_neutral_only(self):
        stops=(0,.333,.667,1)
        self.sim.profile={'short':'CTC-3','icm':False}
        self.sim.snapshot.update(Reverser=1,_special={'Reverser':stops})
        self.sim.read.side_effect=[.667,0.,0.,.333]
        self.ctrl.position(17,'Reverser',.333,42)
        self.assertEqual(self.sim.set.call_args_list,[call('Reverser',.333)]*2)
        self.notice.assert_not_called()
        self.sim.read.side_effect=[.667,1.]
        self.sim.set.reset_mock()
        self.ctrl.position(17,'Reverser',.333,42)
        self.sim.set.assert_called_once_with('Reverser',.333)
        self.sim.snapshot.update(Reverser=.667)
        self.sim.read.reset_mock()
        self.ctrl.position(17,'Reverser',.333,42)
        self.sim.read.assert_not_called()

    def test_handle_off_is_not_full_service(self):
        from profiles import CATALOG
        import handles
        from cab import build,axis_action
        for p in CATALOG:
            if p['short'] not in handles.VALVE_STOPS:continue
            with self.subTest(p=p['short']):
                self.sim.profile=p
                actor=p['aliases'][0]
                steps=handles.for_cab(actor,'F')['TrainBrake'][1]
                sup,off=handles.VALVE_STOPS[p['short']]
                d=self.sim.snapshot
                d.update(_profile=p,TrainBrake=off,_handles={'TrainBrake':steps},speed=0.)
                d['class']=actor
                self.assertFalse(axis_action(p,d,'brake',0))
                keys=build('opstart',p,d)
                self.assertEqual(keys[16].action,('set','TrainBrake',steps[-1]))
                self.assertTrue(keys[18].active)
                self.assertFalse(keys[17].active)
                self.assertEqual(build('rijden',p,d)[27].action,keys[16].action)
                self.sim.set.reset_mock()
                d['speed']=1.
                self.ctrl.perform(17,keys[17].action,42)
                self.sim.set.assert_not_called()
                d['speed']=0.
                self.ctrl.perform(17,keys[17].action,42)
                self.sim.set.assert_called_once_with('TrainBrake',sup)
                d['TrainBrake']=steps[-1]
                self.assertEqual(axis_action(p,d,'brake',1),('set','TrainBrake',steps[-1]))

    def voyager(self):
        from profiles import CATALOG
        from handles import direction_controls, for_cab
        p=next(x for x in CATALOG if x['short']=='XC 220')
        self.sim.profile=p
        d=self.sim.snapshot
        d['class']=p['aliases'][0]
        d.update(_profile=p,MasterKey=1,Reverser=1,CombinedHandle=-.75,
                 _handles={k:v[1] for k,v in for_cab(d['class'],'').items()},
                 _special={k:v[1] for k,v in direction_controls('XC 220','').items()})
        self.sim.read.side_effect=d.__getitem__
        self.sim.set.side_effect=d.__setitem__
        return p,d

    @patch('controller.time.sleep')
    def test_voyager_minimum_and_four_directions(self,delay):
        from cab import build
        p,d=self.voyager()
        d['MasterKey']=0
        start,drive=(build(page,p,d) for page in ('opstart','rijden'))
        self.assertEqual(start[9].action,drive[22].action)
        self.assertEqual([start[j].action[1] for j in (10,11,16,17)],['Z','SHIFT+Z','PAGEUP','SHIFT+PAGEUP'])
        self.ctrl.perform(16,drive[16].action,42)
        self.notice.assert_called_with(16,'Sleutel')
        self.ctrl.perform(8,start[8].action,42)
        self.assertEqual(d['MasterKey'],1)
        for value in (-.75,0.,.25):
            d['CombinedHandle']=value
            self.ctrl.perform(16,drive[16].action,42)
            self.notice.assert_called_with(16,'Min. rem')
        self.ctrl.perform(9,start[9].action,42)
        self.notice.assert_called_with(9,'Eerst nul')
        d.update(speed=1.,CombinedHandle=-.75)
        self.ctrl.perform(22,drive[22].action,42)
        self.notice.assert_called_with(22,'Sta stil')
        self.sim.set.assert_called_once_with('MasterKey',1)
        self.notice.reset_mock()
        d['speed']=0.
        self.ctrl.perform(9,start[9].action,42)
        self.assertEqual(d['CombinedHandle'],-.2)
        self.assertTrue(build('rijden',p,d)[22].active)
        self.sim.set.reset_mock()
        for i in (16,17,18,21):
            self.ctrl.perform(i,(start if i==21 else drive)[i].action,42)
        self.assertEqual(self.sim.set.call_args_list,[call('Reverser',v) for v in (.666,.333,0,1)])
        self.notice.assert_not_called()

    @patch('controller.time.sleep')
    def test_voyager_key_requires_full_service_and_off(self,delay):
        from cab import build
        p,d=self.voyager()
        start=build('opstart',p,d)
        key,full=start[8].action,start[12].action
        self.assertEqual(full,('voyager_max','CombinedHandle',-.75))
        d['CombinedHandle']=-.2
        self.ctrl.perform(8,key,42)
        self.notice.assert_called_with(8,'Max. rem')
        d['speed']=2.
        self.ctrl.perform(12,full,42)
        self.notice.assert_called_with(12,'Sta stil')
        d.update(speed=0.,CombinedHandle=.25)
        self.ctrl.perform(12,full,42)
        self.notice.assert_called_with(12,'Eerst nul')
        self.sim.set.assert_not_called()
        d['CombinedHandle']=-.2
        self.ctrl.perform(12,full,42)
        self.assertTrue(build('opstart',p,d)[12].active)
        d['Reverser']=.333
        self.ctrl.perform(8,key,42)
        self.notice.assert_called_with(8,'Richting')
        d['Reverser']=1
        self.ctrl.perform(8,key,42)
        self.assertEqual(d['MasterKey'],0)
        d['CombinedHandle']=0.
        self.ctrl.perform(8,key,42)
        self.notice.assert_called_with(8,'Max. rem')
        self.ctrl.perform(12,full,42)
        self.ctrl.perform(8,key,42)
        self.assertEqual(self.sim.set.call_args_list,[
            call('CombinedHandle',-.75),call('MasterKey',0),
            call('CombinedHandle',-.75),call('MasterKey',1)])
        self.sim.set.side_effect=None
        self.ctrl.perform(8,key,42)
        self.notice.assert_called_with(8,'Controleer')
        self.assertNotIn('MasterKey',self.ctrl.targets)

    @patch('controller.time.sleep')
    def test_voyager_max_button_rechecks_standstill_before_retry(self,delay):
        from cab import build, axis_action
        p,d=self.voyager()
        d.update(CombinedHandle=0.,MasterKey=0)
        self.sim.set.side_effect=None
        self.sim.read.side_effect=[0.,0.,-.2,.5]
        self.ctrl.perform(12,build('opstart',p,d)[12].action,42)
        self.sim.set.assert_called_once_with('CombinedHandle',-.75)
        self.notice.assert_called_with(12,'Sta stil')
        d['speed']=10.
        self.sim.read.side_effect=[0.,-.2,-.75]
        self.sim.set.reset_mock()
        self.ctrl.perform(81,axis_action(p,d,'brake',1.),42)
        self.assertEqual(self.sim.set.call_args_list,[call('CombinedHandle',-.75)]*2)

    @patch('controller.time.sleep')
    def test_voyager_feedback_and_interlocks(self,delay):
        from cab import build
        p,d=self.voyager()
        d['CombinedHandle']=-.2
        cmd=build('rijden',p,d)[16].action
        self.sim.read.side_effect=[0, 1,-.75, 1,-.2,.3]
        for hint in ('Sleutel','Min. rem','Sta stil'):
            self.ctrl.perform(16,cmd,42)
            self.notice.assert_called_with(16,hint)
        self.sim.set.assert_not_called()
        self.sim.read.side_effect=d.__getitem__
        self.sim.set.side_effect=None
        self.ctrl.perform(16,cmd,42)
        self.sim.set.assert_called_once_with('Reverser',.666)
        self.notice.assert_called_with(16,'Controleer')
        self.assertNotIn('Reverser',self.ctrl.targets)
        d.update(speed=10.,CombinedHandle=0.)
        self.sim.set.reset_mock()
        self.ctrl.perform(28,build('rijden',p,d)[28].action,42)
        self.sim.set.assert_called_once_with('CombinedHandle',-.2)

    @patch('controller.time.sleep')
    def test_voyager_retry_braking_only_at_minimum(self,delay):
        p,d=self.voyager()
        self.sim.set.side_effect=None
        for initial,target,readings,writes in ((0,-.75,[-.2,-.75],2),(0,-.75,[-.2,-.2],2),
                  (0,-.75,[-.35],1),(-.75,-.35,[-.2],1),(-.75,-.2,[-.2],1),(0,.25,[],1)):
            with self.subTest(initial=initial,target=target,readings=readings):
                self.ctrl.targets.clear()
                d['CombinedHandle']=initial
                self.sim.set.reset_mock()
                self.notice.reset_mock()
                self.sim.read.side_effect=readings
                self.ctrl.position(4,'CombinedHandle',target,42)
                self.assertEqual(self.sim.set.call_args_list,[call('CombinedHandle',target)]*writes)
                if readings and readings[-1]!=target:self.notice.assert_called_once_with(4,'Controleer')
                else:self.notice.assert_not_called()
        d['CombinedHandle']=0.
        self.sim.read.side_effect=None
        self.sim.read.return_value=-.2
        for guard in ('focus','stopping','cab','cancel','invalid'):
            self.ctrl.targets.clear()
            self.focus.return_value=guard!='focus'
            self.sim.valid.return_value=guard!='invalid'
            self.ctrl.stopping=guard=='stopping'
            self.ctrl.cancel_before=10**30 if guard=='cancel' else 0
            self.sim.set.reset_mock()
            self.ctrl.position(4,'CombinedHandle',-.75,43 if guard=='cab' else 42)
            self.sim.set.assert_called_once_with('CombinedHandle',-.75)

    def test_four_position_key_interlock(self):
        self.sim.profile={'short':'153 PRM','icm':False}
        d=self.sim.snapshot
        d.update(_profile=self.sim.profile,MasterKey=0,Reverser=0,Throttle=0,
                 _handles={'Throttle':(0,.1,1)},_special={'Reverser':(.25,.5,.75,0),'MasterKey':(0,1)})
        def action(name,value):self.ctrl.perform(8,('set',name,value),42)
        action('Reverser',.5)
        self.sim.set.assert_not_called()
        action('MasterKey',1)
        self.sim.set.assert_called_once_with('MasterKey',1)
        d['MasterKey']=1
        action('Reverser',.5)
        self.sim.set.assert_called_with('Reverser',.5)
        d['Reverser']=.5
        self.sim.set.reset_mock()
        action('MasterKey',0)
        d['Throttle']=.1
        action('Reverser',.75)
        d.update(Throttle=0,speed=1.)
        action('Reverser',0)
        self.sim.set.assert_not_called()

    def setUp(self):
        self.sim = Mock(snapshot={'_id': 42, 'speed': 0.}, profile={'short':'SNG 3','icm':False},
                        nodes={}, springs=set(), last=0.)
        self.sim.valid.return_value = True
        self.notice = Mock()
        self.ctrl = Control(self.sim, self.notice)
        self.addCleanup(self.ctrl.close)
        focus = patch('controller.active_game',return_value=True)
        self.focus = focus.start()
        self.addCleanup(focus.stop)

    @patch('controller.time.sleep')
    def test_idle_retries_only_the_minimum_detent(self, delay):
        for train in ('ICE 3M','ICE T','DB 766','766 TTC','BR 146.2','146 TTC','BR 185.2','BR 185.5'):
            self.sim.profile={'short':train,'icm':False}
            for initial,readings,writes,ok in ((.19,[.10000001,0],2,True),
                    (.19,[0],1,True),(.19,[.32],1,False),(.1,[.1],1,False),
                    (.19,[.1,.1],2,False)):
                with self.subTest(train=train,initial=initial,readings=readings):
                    self.sim.snapshot.update(Throttle=initial)
                    self.sim.read.side_effect=readings
                    self.sim.set.reset_mock()
                    self.notice.reset_mock()
                    self.ctrl.position(26,'Throttle',0,42)
                    self.assertEqual(self.sim.set.call_args_list,[call('Throttle',0)]*writes)
                    self.assertEqual('Throttle' in self.ctrl.targets,ok)
                    if not ok:self.notice.assert_called_once_with(26,'Controleer')
        self.sim.set.reset_mock()
        self.sim.read.side_effect=[.1]
        self.focus.return_value=False
        self.ctrl.position(26,'Throttle',0,42)
        self.sim.set.assert_called_once_with('Throttle',0)

    @patch('controller.time.sleep')
    def test_sng_at_detent_only(self,delay):
        self.sim.snapshot.update(_handles={'CombinedHandle':tuple(i/10 for i in range(-9,11))})
        for want, stop in ((0., -.1), (-.8, 0), (-.9, -.1), (-.9, -.89)):
            with self.subTest(want=want, stop=stop):
                self.ctrl.targets.clear()  # Each throw has its own starting position.
                self.sim.snapshot.update(CombinedHandle=.4 if want<0 else -.8)
                self.sim.set.reset_mock()
                self.sim.read.side_effect = [stop, want]
                self.ctrl.position(4,'CombinedHandle',want,42)
                self.assertEqual(self.sim.set.call_args_list, [call('CombinedHandle',want)]*2)
                self.notice.assert_not_called()
        self.sim.read.side_effect = [-.4]
        self.ctrl.targets.clear()
        self.sim.set.reset_mock()
        self.ctrl.position(4,'CombinedHandle',-.7,42)
        self.sim.set.assert_called_once_with('CombinedHandle',-.7)
        self.notice.assert_called_once_with(4,'Controleer')
        self.assertNotIn('CombinedHandle', self.ctrl.targets)

    @patch('controller.time.sleep')
    def test_sng_full_service_does_not_accept_99_percent(self,delay):
        self.sim.snapshot.update(CombinedHandle=.3,_handles={'CombinedHandle':tuple(i/10 for i in range(-9,11))})
        for feedback,expected in (([0.,-.1,-.89,-.9],True),([-.89,-.89],False),
                                  ([-.1,0.],False),([-.885],False),([-1.],False)):
            with self.subTest(feedback=feedback):
                self.ctrl.targets.clear()
                self.sim.set.reset_mock()
                self.notice.reset_mock()
                self.sim.read.side_effect=feedback
                self.ctrl.position(4,'CombinedHandle',-.9,42)
                self.assertEqual(self.sim.set.call_args_list,[call('CombinedHandle',-.9)]*len(feedback))
                self.assertEqual('CombinedHandle' in self.ctrl.targets,expected)
                if not expected:self.notice.assert_called_once_with(4,'Controleer')

    def test_no_retry_into_traction_or_new_cab(self):
        self.sim.snapshot.update(CombinedHandle=-.6,_handles={'CombinedHandle':(-.9,-.6,-.1,0.,.2)})
        self.ctrl.position(4, 'CombinedHandle', .2, 42)
        self.sim.read.assert_not_called()
        self.sim.read.return_value = -.1
        self.ctrl.position(4,'CombinedHandle',0.,43)
        self.focus.return_value = False
        self.ctrl.position(4,'CombinedHandle',0.,42)
        self.assertEqual(self.sim.set.call_count,3)

    def test_rocker_only_has_one_owner(self):
        self.sim.nodes = dict(HornHigh='Horn', HornLow='Horn')
        self.sim.springs = set(self.sim.nodes)
        for i, cmd in ((1,('hold','HornHigh',1,.5)), (2,('hold','HornLow',0,.5)),
                       (2,('up',)), (1,('up',))):
            self.ctrl.queue(i,cmd)
        self.ctrl.pending.join()
        self.assertEqual(self.sim.set.call_args_list,[
            call('HornHigh',1,'Interacting'), call('HornHigh',1),
            call('HornHigh',.5), call('HornHigh',0,'Interacting')])
        self.assertFalse(self.ctrl.active)

    def test_cannot_toggle_isolators_on_the_move(self):
        self.sim.snapshot['speed'] = 1.
        for n in ('PZBSwitch','SifaSwitch','DSDSwitch'):
            self.ctrl.perform(7, ('step',n,(0,1),1,True),42)
        self.ctrl.perform(7, ('enable_atb',),42)
        self.sim.set.assert_not_called()
        self.assertEqual(self.notice.call_args_list, [call(7,'Sta stil')]*4)

    def test_dynamic_brake_blocks_fresh_traction_command(self):
        self.sim.snapshot.update({'class':'AC4400CW_RVM_C', 'Throttle':.2})
        self.sim.read.return_value=-.2
        self.ctrl.position(25,'Throttle',.3,42)
        self.sim.set.assert_not_called()
        self.sim.read.return_value=.2
        self.ctrl.position(25,'Throttle',.3,42)
        self.sim.set.assert_called_once_with('Throttle',.3)
