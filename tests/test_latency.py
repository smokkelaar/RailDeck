"""Deterministic latency regressions, with no GUI, USB, keystrokes or HTTP."""
import queue
import sys
import threading
import time
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import app
from cab import axis_action
from controller import Control
from desk import Desk
import handles
from profiles import CATALOG
from simulator import Sim, SimError


def profile(short):
    return next(p for p in CATALOG if p['short']==short)


def live_desk(short):
    """The worker accepts commands immediately but the next poll has not arrived."""
    desk=Desk()
    p=profile(short)
    actor=p['aliases'][0]
    controls={n:v for n,(_,v) in handles.for_cab(actor,'F').items()}
    seat=(1,actor,'first','F')
    d={'_profile':p,'class':actor,'_id':seat,'_handles':controls,'speed':0.,
       **{n:levels[0] for n,levels in controls.items()}}
    if 'CombinedHandle' in d:
        d['CombinedHandle']=handles.neutral(actor)
    sent=[]
    desk.demo=None
    desk.epoch=seat
    desk.p,desk.d=p,d
    desk.sim=SimpleNamespace(snapshot=d,identity=seat,status=short,valid=lambda:True,
                             last=time.monotonic(),frame=1,changed=Mock())
    desk.ctrl=SimpleNamespace(pending=SimpleNamespace(unfinished_tasks=0),
                              queue=lambda i,cmd,epoch:sent.append(cmd))
    return desk,sent


class XLDisplay(unittest.TestCase):
    def test_press_and_speed_are_first_across_page_change(self):
        state=SimpleNamespace(linked=False,frames=[object() for _ in range(32)],
                              events=queue.Queue(),stop=threading.Event(),
                              desk=SimpleNamespace(generation=1,level=0),priority=(26,))
        writes=[]
        class FakeXL:
            reads=0
            def read(self):
                self.reads+=1
                if self.reads>100:state.stop.set()
                if len(writes)==32:
                    state.priority=(17,)
                    state.frames=[object() for _ in range(32)]
                if len(writes)>=64:state.stop.set()
            def draw(self,i,frame):
                writes.append(i)
            def brightness(self,level):pass
            def close(self):state.stop.set()
        with patch.dict(sys.modules,device=SimpleNamespace(Device=FakeXL)):
            app.deck_io(state)
        self.assertEqual(writes[:2],[26,1])
        self.assertEqual(writes[32:34],[17,1])
        self.assertCountEqual(writes,list(range(32))*2)

    def test_minimized_window_keeps_sending_xl_frames(self):
        desk=Desk()
        self.addCleanup(desk.close)
        desk.practice(profile('SNG 3'))
        ui=SimpleNamespace(desk=desk,win=Mock(),prev=[None]*32,mouse=None,v=Mock(),
                           update_status=Mock(),images=[None]*32,s=96,canvas=Mock(),items=list(range(32)))
        ui.win.state.return_value='iconic'
        with patch.object(app,'draw',return_value=object()),patch.object(app.ImageTk,'PhotoImage') as photos:
            app.App.draw(ui,time.monotonic())
            self.assertEqual(len(ui.frames),32)
            ui.win.state.assert_called_once()
            photos.assert_not_called()
            ui.v.show.assert_not_called()
            ui.update_status.assert_not_called()
            ui.win.state.return_value='normal'
            app.App.draw(ui,time.monotonic())
            self.assertEqual(photos.call_count,32)
            ui.v.show.assert_called_once()
            ui.update_status.assert_called_once()


class PhysicalFeedback(unittest.TestCase):
    def select(self,short):
        self.desk,self.sent=live_desk(short)
        self.now=self.desk.sim.last
        self.config={'enabled':True,'axes':{'power':('X',0,1),'brake':('Y',0,1)}}
        self.sample()

    def sample(self,power=0.,brake=0.):
        self.now+=.04
        self.desk.panel.sample(('TSC-X',{'X':power,'Y':brake},set()),self.config,self.now)

    def target(self,role,value):
        action=axis_action(self.desk.p,self.desk.d,role,value)
        self.assertTrue(action)
        return action

    def test_idle_return_precedes_feedback(self):
        for short in ('BR 146.2','SD40-2','SNG 3'):
            with self.subTest(train=short):
                self.select(short)
                self.sample(power=1)
                self.sample(power=0)
                self.assertEqual(self.sent,[self.target('power',1),self.target('power',0)])

    def test_brake_applies_and_releases_between_two_polls(self):
        for short in ('BR 146.2','SNG 3','BR 425'):
            with self.subTest(train=short):
                self.select(short)
                self.sample(brake=1)
                self.sample(brake=0)
                self.assertEqual(self.sent,[self.target('brake',1),self.target('brake',0)])

    def test_combined_power_idle_brake_and_release_before_feedback(self):
        for short in ('SNG 3','BR 425'):
            with self.subTest(train=short):
                self.select(short)
                self.sample(power=1)
                self.sample()
                self.sample(brake=1)
                self.sample()
                self.assertEqual(self.sent,[self.target('power',1),self.target('power',0),
                                            self.target('brake',1),self.target('brake',0)])

    def test_braking_supersedes_power_on_shared_handle(self):
        self.select('SNG 3')
        self.sample(power=1)
        self.sample(power=1,brake=1)
        self.sample(power=1,brake=0)
        self.sample(power=.8)
        self.sample()
        self.assertEqual(self.sent,[self.target('power',1),self.target('brake',1),
                                    self.target('brake',0)])

    def test_brake_excursion_entirely_during_busy_worker_cuts_traction(self):
        for short in ('SNG 3','BR 425'):
            for confirmed in (False,True):
                with self.subTest(train=short,feedback=confirmed):
                    self.select(short)
                    power=self.target('power',1)
                    coast=self.target('power',0)
                    self.sample(power=1)
                    if confirmed:
                        self.desk.d['CombinedHandle']=power[2]
                    self.desk.ctrl.pending.unfinished_tasks=1
                    self.sample(power=1,brake=1)
                    self.sample(power=1,brake=0)
                    self.desk.ctrl.pending.unfinished_tasks=0
                    self.sample(power=1)
                    self.assertEqual(self.sent,[power,coast])
                    self.sample(power=.8)
                    self.sample()
                    self.assertEqual(self.sent,[power,coast])

    def test_reconnecting_with_an_unmatched_brake_preserves_cab_traction(self):
        self.select('SNG 3')
        self.desk.d['CombinedHandle']=self.target('power',1)[2]
        self.desk.panel.detach()
        # The brake started away from its in-game position. Returning to
        # zero for the first time is pickup, not an accepted brake command.
        self.desk.ctrl.pending.unfinished_tasks=1
        self.sample(power=0,brake=1)
        self.sample(power=0,brake=.55)
        self.sample(power=0,brake=0)
        self.desk.ctrl.pending.unfinished_tasks=0
        self.sample()
        self.assertEqual(self.sent,[])

    def test_axis_motion_within_a_notch_is_one_command(self):
        self.select('BR 146.2')
        for raw in (.26,.28,.30):
            self.sample(power=raw)
        self.assertEqual(self.sent,[self.target('power',.30)])

    def test_pending_release_survives_worker_delay(self):
        self.select('BR 146.2')
        self.sample(power=1)
        self.desk.ctrl.pending.unfinished_tasks=1
        self.sample()
        self.desk.ctrl.pending.unfinished_tasks=0
        self.sample()
        self.assertEqual(self.sent,[self.target('power',1),self.target('power',0)])

    def test_idle_held_through_a_slow_write(self):
        self.select('BR 146.2')
        self.sample(power=1)
        self.desk.ctrl.pending.unfinished_tasks=1
        # A 600 ms write overlaps a return to idle. The lever stays there.
        for _ in range(15):
            self.sample()
        self.desk.ctrl.pending.unfinished_tasks=0
        self.sample()
        self.assertEqual(self.sent,[self.target('power',1),self.target('power',0)])

    def test_expired_power_increase_is_not_replayed(self):
        self.select('BR 146.2')
        self.desk.ctrl.pending.unfinished_tasks=1
        for _ in range(25):
            self.sample(power=1)
        self.desk.ctrl.pending.unfinished_tasks=0
        self.sample(power=1)
        self.assertEqual(self.sent,[])

    def test_held_service_brake_survives_slow_worker(self):
        for short in ('SNG 3','BR 425','802 ×5','XC 220','BR 146.2','SD40-2'):
            with self.subTest(train=short):
                self.select(short)
                self.sample(power=1)
                power=self.sent[-1]
                self.desk.d[power[1]]=power[2]
                brake=self.target('brake',1)
                self.desk.ctrl.pending.unfinished_tasks=1
                for _ in range(18):
                    self.sample(1,1)
                self.desk.ctrl.pending.unfinished_tasks=0
                self.sample(1,1)
                self.sample(1,1)
                self.assertEqual(self.sent,[power,brake])

    def test_slow_brake_cannot_reduce_newer_cab_braking(self):
        for short in ('SNG 3','BR 146.2'):
            with self.subTest(train=short):
                self.select(short)
                full=self.target('brake',1)
                self.desk.ctrl.pending.unfinished_tasks=1
                for _ in range(18):
                    self.sample(brake=.4)
                self.desk.d[full[1]]=full[2]
                self.desk.ctrl.pending.unfinished_tasks=0
                self.sample(brake=.4)
                self.assertEqual(self.sent,[])

    def test_absent_brake_axis_forgets_pending_request(self):
        self.select('SNG 3')
        self.desk.ctrl.pending.unfinished_tasks=1
        self.sample(brake=1)
        self.now+=.04
        self.desk.panel.sample(('TSC-X',{'X':0.},set()),self.config,self.now)
        self.desk.ctrl.pending.unfinished_tasks=0
        self.sample(brake=1)
        self.assertEqual(self.sent,[])

    def test_idle_return_during_an_unusually_slow_poll(self):
        self.select('BR 146.2')
        self.sample(power=1)
        # No new dashboard for 960 ms, still within Sim.valid's 1350 ms.
        for _ in range(24):
            self.sample(power=1)
        self.sample()
        self.assertEqual(self.sent,[self.target('power',1),self.target('power',0)])

    def test_no_pending_axis_command_after_cab_change(self):
        self.select('BR 146.2')
        self.desk.ctrl.pending.unfinished_tasks=1
        self.sample(power=1)
        self.desk.sim.snapshot={**self.desk.d,'_id':(2,self.desk.d['class'],'other','F')}
        self.desk.sim.identity=self.desk.sim.snapshot['_id']
        self.desk.tick(self.now)
        self.desk.ctrl.pending.unfinished_tasks=0
        self.sample(power=1)
        self.assertEqual(self.sent,[])


class XLInput(unittest.TestCase):
    @staticmethod
    def desktop(desk):
        # Only the frame dispatcher runs. No Tk root, files, timers or reader.
        window=app.App.__new__(app.App)
        window.desk=desk
        window.lastcheck=float('inf')
        window.lastdraw=0
        window.events=queue.SimpleQueue()
        window.pressed=set()
        window.mouse=window.reader=window.cal=None
        window.display=desk.keys()
        window.drawn_mode=(desk.page,desk.generation)
        window.draw=Mock()
        window.win=Mock()
        return window

    def test_xl_release_queued_before_demo_repeat(self):
        desk=Desk()
        desk.goto('rijden')
        window=self.desktop(desk)
        desk.down(25)
        before=desk.d['Throttle']
        self.assertGreater(before,0)
        desk.held[25][2]=0.   # repeat timer is due in this frame
        window.pressed={25}
        window.events.put(({},set()))
        window.frame()
        self.assertNotIn(25,desk.held)
        self.assertEqual(desk.d['Throttle'],before)

    def test_xl_release_queued_before_live_repeat(self):
        desk,sent=live_desk('BR 146.2')
        desk.goto('rijden')
        window=self.desktop(desk)
        desk.down(25)
        self.assertEqual(len(sent),1)
        desk.held[25][2]=0.
        window.pressed={25}
        window.events.put(({},set()))
        window.frame()
        self.assertEqual(len(sent),1)

    def test_xl_release_cancels_setup_even_if_desktop_was_busy(self):
        desk,sent=live_desk('ICMm 3')
        desk.goto('opstart')
        window=self.desktop(desk)
        index=next(i for i,k in enumerate(window.display) if k.action==('setup',))
        desk.down(index)
        desk.held[index][1]-=1.1
        desk.held[index][2]=0.
        window.pressed={index}
        window.events.put(({},set()))
        window.frame()
        self.assertEqual(sent,[])

    def test_old_xl_press_is_not_replayed_in_the_next_demo(self):
        desk=Desk()
        old=desk.generation
        desk.practice(profile('SNG 3'))
        desk.goto('rijden')
        window=self.desktop(desk)
        window.events.put(({25:(old,window.display[25].action)},{25}))
        window.events.put(({},set()))
        with patch.object(desk.demo,'press') as press:
            window.frame()
            press.assert_not_called()

    def test_xl_partial_page_change_does_not_turn_a_horn_into_power(self):
        desk,sent=live_desk('SNG 3')
        desk.goto('rijden')
        window=self.desktop(desk)
        old=window.display
        window.frames=app.DeckFrame([object() for _ in old],desk.generation,old)
        window.stop=threading.Event()
        window.linked=False
        window.priority=()
        desk.goto('standen')
        window.display=desk.keys()
        window.drawn_mode=(desk.page,desk.generation)
        power=window.display[14].action
        self.assertNotEqual(power,old[14].action)
        self.assertEqual(power[:2],('set','CombinedHandle'))
        self.assertEqual(window.display[31].action,old[31].action)
        self.assertEqual(old[31].action[0],'emergency')
        next_frame=app.DeckFrame([object() for _ in old],desk.generation,window.display)
        class FakeXL:
            reads=writes=0
            def read(self):
                self.reads+=1
                if self.reads>100:window.stop.set()
                if self.reads==1:return {14}
                if self.reads==2:return set()
                if self.writes==32:
                    window.frames=next_frame
                    window.priority=(0,)
                if 32<self.writes<37 and not getattr(self,'pressed',False):
                    self.pressed=True
                    return {14,31}
                if self.writes>=64:
                    window.stop.set()
                    return set()
            def draw(self,i,frame):
                self.writes+=1
            def brightness(self,level):pass
            def close(self):pass
        with patch.dict(sys.modules,device=SimpleNamespace(Device=FakeXL)):
            app.deck_io(window)
        window.frame()
        self.assertEqual(sent,[old[31].action])
        self.assertFalse(window.pressed or desk.held)
        window.events.put(({14:next_frame.bindings[14]},{14}))
        window.frame()
        self.assertEqual(sent[-1],power)


class MomentaryContact(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch('controller.active_game',return_value=True))
        self.enterContext(patch('controller.tap',side_effect=AssertionError('unexpected key')))
        self.sim=SimpleNamespace(profile=profile('BR 146.2'),nodes={'HornHigh':'Horn'},
                                 springs={'HornHigh'},identity=1,snapshot={'_id':1},
                                 valid=lambda:True)
        self.writes=[]
        self.timeout=False
        self.sim.set=self.write_then_switch
        self.ctrl=Control(self.sim,Mock())
        self.addCleanup(self.ctrl.close)

    def write_then_switch(self,*args):
        self.writes.append((self.sim.identity,args))
        if len(self.writes)==1:
            self.sim.identity=2
            self.sim.snapshot={'_id':2}
            if self.timeout:
                raise SimError('TimeoutError')

    def test_cab_switch_during_press_stops_second_write(self):
        self.ctrl.perform(14,('hold','HornHigh',1,.5),1)
        self.assertEqual(self.writes,[(1,('HornHigh',1,'Interacting'))])

    def test_cab_switch_during_release_stops_interacting_write(self):
        self.ctrl.active[14]=('HornHigh',.5,1)
        self.ctrl.release(14)
        self.assertEqual(self.writes,[(1,('HornHigh',.5))])

    def test_timed_out_release_never_retries_in_the_new_cab(self):
        self.timeout=True
        self.ctrl.active[14]=('HornHigh',.5,1)
        self.ctrl.release(14)
        self.assertEqual(self.writes,[(1,('HornHigh',.5))])


class PollScheduling(unittest.TestCase):
    def setUp(self):
        self.now=100.
        self.enterContext(patch('simulator.time',SimpleNamespace(monotonic=lambda:self.now,sleep=self.advance)))
        self.enterContext(patch('simulator.key_path',return_value=None))
        self.sim=s=Sim()
        s.online=s.subscribed=True
        s.profile=profile('ICMm 3')
        s.identity=(1,s.profile['aliases'][0],'mock','')
        s.fast=s.slow=()
        s.refresh=self.refresh
        s.request=self.timeout
        s.unsubscribe=Mock()
        self.polls=[]

    def advance(self,seconds):
        self.now+=seconds

    def test_last_contact_still_pending_until_response(self):
        s=self.sim
        s.nodes={'MasterKey':'ReverserHandle_F'}
        s.pending_checks=['MasterKey']
        def verify(*args,**kwargs):
            self.assertEqual(s.pending_checks,['MasterKey'])
            self.assertNotIn('MasterKey',s.confirmed)
            return {'NodeName':'ReverserHandle_F','Endpoints':[{'Name':'InputValue','Writable':True}]}
        s.request=verify
        s.check_next()
        self.assertIn('MasterKey',s.confirmed)
        self.assertFalse(s.pending_checks)

    def timeout(self,route,verb='GET',timeout=1.2):
        self.advance(timeout)
        raise SimError('TimeoutError')

    def refresh(self,details=False):
        if details:
            return {}
        self.polls.append(self.now)
        return {'class':self.sim.identity[1],'vehicle':'mock','speed':0.,'TrainBrake':.3}

    def test_speed_reply_time_counts_towards_next_frame(self):
        s=self.sim
        for speed,reply,interval in ((0.,.05,.28),(5.,.05,.15),(5.,.27,.33)):
            with self.subTest(speed=speed,reply=reply):
                def refresh(details=False):
                    if details:return {}
                    self.advance(reply)
                    return {**self.refresh(), 'speed':speed}
                s.refresh=refresh
                before=self.now
                delay=s._poll()
                self.assertAlmostEqual(self.now-before+delay,interval)
                self.assertGreaterEqual(delay,.06)

    def test_idle_poll_can_be_woken_after_a_command(self):
        s=self.sim
        # Simulate a key press just after the idle speed poll. The second
        # poll should not wait a full idle interval. No real timer runs.
        def wait(seconds):
            self.advance(seconds)
            if len(self.polls)>=2:
                s.stop.set()
            else:
                s.changed()
            return s.stop.is_set()
        s.stop.wait=wait
        def wake_wait(timeout):
            if not s.wake.is_set():
                self.advance(timeout)
            return s.wake.is_set()
        s.wake.wait=wake_wait
        def speed_poll(details=False):
            data=self.refresh(details)
            if len(self.polls)>=2:
                s.stop.set()
            return data
        s.refresh=speed_poll
        s.watch()
        self.assertGreaterEqual(len(self.polls),2)
        self.assertLess(self.polls[1]-self.polls[0],.15)

    def test_slow_cab_setup_cannot_starve_the_speed_subscription(self):
        s=self.sim
        s.nodes={'CabLight':'CabLight'}
        s.pending_checks=['CabLight']
        s.slow=('CabLight',)
        jobs=set()
        def unavailable(route,verb='GET',timeout=1.2):
            jobs.add('register' if verb=='POST' else 'check')
            self.timeout(route,verb,timeout)
        def refresh(details=False):
            if details:
                jobs.add('detail')
                return self.timeout('subscription',timeout=.85)
            return self.refresh()
        s.request=unavailable
        s.refresh=refresh
        for _ in range(10):
            delay=s._poll()
            self.assertTrue(s.valid(),f'Speed sample already {self.now-s.last:.2f} s old')
            self.advance(delay)
        self.assertEqual(jobs,{'check','register','detail'})


if __name__=='__main__':
    unittest.main()
