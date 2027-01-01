"""Translate the key pressed into the selected cab action. All changes are user-driven."""
import logging
import queue
from itertools import count
from math import isfinite
import threading
import time
import handles
import german_cabs
import steam_cab
import doors
import protection
from simulator import SimError, closest, LAMPS, LIGHTS
from windows_io import active_game,tap,display_press, key_down, key_up

SPRING = {'DoorBuzzer','MCB','Pantograph','HandbrakeController','PassengerDoorsSelector','TrainBrake'}
STATIONARY = {'DeadManFuse','\\','SHIFT+\\','PZBSwitch','SifaSwitch','DSDSwitch','AWSSwitch','Reverser','MasterKey','MainModeSelector','CabDoorExt','PassengerDoorsSelector','ATBFuse',
              'UncoupleValve','UncouplePedal','BrakeKey','BrakeCutIn','HandbrakeController','CabEnable','BrakeHandle','BrakeValve',
              'ParkApply','ParkRelease','DoorSide','BrakeTest','Cleaning','Dispatch','ArrowPlug','DRASwitch',
              *doors.BUTTONS,*handles.TUBE_SWITCHES,*protection.US_START,'USCutInButton','USFreight','USLead'}
class Control:
    def talent_active(self):
        # A switch movement can change the active cab independently of
        # the apparent key position. Prefer TSW's direction indicator.
        if 'CabActive' in self.sim.snapshot:
            return self.sim.read('CabActive') is True
        return self.sim.read('CabEnable')==1

    def __init__(self,sim,notice):
        self.sim=sim
        self.notice=notice
        self.active={}
        self.keys={}
        self.targets={}
        self.pending=queue.PriorityQueue()
        self.order=count()
        self.stopping=False
        self.cancel_before=0
        self.worker=threading.Thread(target=self.process,daemon=True,name='Bediening')
        self.worker.start()

    def queue(self,index,action,identity=None):
        now=time.perf_counter_ns()
        if action[0]=='emergency':self.cancel_before=now
        self.pending.put((0 if action[0]=='emergency' else 1,now,next(self.order),index,action,identity or self.sim.snapshot.get('_id')))

    def close(self):
        self.stopping=True
        self.queue(-1,('quit',))
        self.worker.join(4)

    def release_key(self,index,wait=True):
        held=self.keys.pop(index,None)
        if not held:return
        names,_,_,start=held
        # A short press still has to last a few game frames.
        if wait:time.sleep(max(0,min(.095,start+.095-time.monotonic())))
        try:key_up(names)
        except OSError:
            logging.warning('Toets %s niet losgelaten',names)
            self.notice(index,'Controleer')

    def check_keys(self):
        """Release a held game key as soon as holding it is no longer certain."""
        for index,(_,vehicle,end,_) in list(self.keys.items()):
            if (self.stopping or time.monotonic()>=end or not self.sim.valid()
                    or self.sim.snapshot.get('_id')!=vehicle or not active_game()):
                self.release_key(index)

    def release(self,index):
        self.release_key(index)
        if index not in self.active:return
        name,rest,vehicle=self.active.pop(index)
        for attempt in range(2):
            if self.sim.snapshot.get('_id')!=vehicle:return
            try:
                try:
                    self.sim.set(name,rest)
                    if name=='Power363' and rest==0:
                        # One detent per command: run up has to pass two others.
                        for _ in range(3):
                            time.sleep(.075)
                            if abs(self.sim.read(name))<.008:break
                            if self.sim.snapshot.get('_id')!=vehicle:return
                            self.sim.set(name,rest)
                finally:
                    if (self.sim.snapshot.get('_id')==vehicle and
                            ((name in SPRING and self.sim.profile['icm']) or name in self.sim.springs)):
                        self.sim.set(name,0,'Interacting')
                return
            except SimError:
                if attempt:
                    logging.warning('Loslaten %s niet bevestigd',name)
                    self.notice(index,'Controleer')
                time.sleep(.025)
            except Exception:
                # Keep the input worker alive so that a later stop or brake
                # command can still run after a broken spring return.
                logging.exception('Fout bij loslaten %s',name)
                self.notice(index,'Controleer')
                return

    def release_all(self):
        for index in list(self.keys):self.release_key(index)
        for index in list(self.active): self.release(index)

    def process(self):
        while True:
            if self.keys:self.check_keys()
            try:
                _,stamp,_,i,action,vehicle=self.pending.get(timeout=.1)
            except queue.Empty:
                if self.active and (not self.sim.valid() or not active_game()): self.release_all()
                continue
            try:
                op=action[0]
                if op!='up':
                    # A held Shift or key must not combine with the next key.
                    for index in list(self.keys):self.release_key(index,op!='emergency')
                if op=='quit':
                    self.release_all()
                    return
                if op=='up':
                    self.release(i)
                    continue
                if op=='disconnect':
                    self.cancel_before=max(self.cancel_before,stamp)
                    self.release_all()
                    continue
                if self.stopping or stamp<self.cancel_before:continue
                if op!='emergency' and time.perf_counter_ns()-stamp>850000000:
                    self.notice(i,'Nogmaals')
                    continue
                if not active_game():
                    self.notice(i,'Open TSW')
                    continue
                if not self.sim.valid() or self.sim.snapshot.get('_id')!=vehicle:
                    self.notice(i,'Geen cabine')
                    continue
                self.perform(i,action,vehicle)
            except Exception:
                logging.exception('Fout knop %s',i+1)
                self.notice(i,'Geen actie')
                if i in self.active or i in self.keys:self.release(i)
            finally:self.pending.task_done()

    def release_111(self,vehicle,start):
        """Check pneumatic demand separately from the visible handle on the 111."""
        sim=self.sim
        demand=sim.read('ValveDemand')
        if type(demand) not in (int,float) or not 0<=demand<=.81:
            return False
        if demand<.01:
            return True
        # A long throw to Running can leave the pneumatic signal one position
        # behind. Repeat once inside Running only after verifying the lever
        # and a known service demand. Never cross into overcharge.
        if (not .19<=demand<=.81 or not abs(sim.read('TrainBrake')-.1)<.001
                or self.stopping or not sim.valid() or sim.snapshot.get('_id')!=vehicle
                or self.cancel_before>start or not active_game()):
            return False
        sim.set('TrainBrake',.105)
        time.sleep(.095)
        actual=sim.read('TrainBrake')
        demand=sim.read('ValveDemand')
        return (abs(actual-.1)<.001 and type(demand) in (int,float)
                and 0<=demand<.01 and sim.snapshot.get('_id')==vehicle)

    def position(self,i,name,value,vehicle,direction=False,stationary=False,observed=None):
        """Retry only at known intermediate detents, once per detent."""
        sim=self.sim
        start=time.perf_counter_ns()
        if name=='ArrowHandle':
            current=sim.read('ArrowHandle')
            if not sim.read('ArrowPlug'):
                self.notice(i,'Sleutel')
                return
            if direction:
                if abs(current)>.21 or value not in (-.2,0,.2) or current*value<0:
                    self.notice(i,'Eerst nul')
                    return
            elif abs(current)<.15 or current*value<=0:
                self.notice(i,'Richting')
                return
            if (self.stopping or not sim.valid() or sim.snapshot.get('_id')!=vehicle
                    or self.cancel_before>start or not active_game()):return
        if name=='Throttle':
            if (sim.profile['short']=='ÖBB 1116' and value>0
                    and 'Reverser' in sim.snapshot.get('_special',{})):
                current=sim.read('Throttle')
                if value>current+.001:
                    direction_reading=sim.read('Reverser')
                    if not any(abs(direction_reading-level)<.012 for level in (0.,1.)):
                        self.targets.pop(name,None)
                        self.notice(i,'Richting')
                        return
                if (self.stopping or not sim.valid() or sim.snapshot.get('_id')!=vehicle
                        or self.cancel_before>start or not active_game()):return
            if german_cabs.invalid_selector(sim.snapshot):
                self.notice(i,'Geen stand')
                return
            gate=handles.guarded_power(sim.snapshot.get('class'))
            if gate:
                if value not in gate[1] or not handles.in_power_range(gate,sim.read('Throttle')):
                    self.targets.pop(name,None)
                    self.notice(i,'Dyn. rem')
                    return
                if (self.stopping or not sim.valid() or sim.snapshot.get('_id')!=vehicle
                        or self.cancel_before>start or not active_game()):return
        initial=sim.snapshot.get(name) if observed is None else observed
        train=sim.profile['short']
        prior=self.targets.get(name)
        if (observed is None and name=='CombinedHandle' and train in ('802 ×5','802 ×9','SNG 3','BR 425','ÖBB 4024','XC 220','LU 1972')
                and prior and prior[0]==vehicle and value<=handles.neutral(sim.snapshot.get('class'))
                and initial!=prior[1] and 0<=time.monotonic()-prior[2]<1.35
                and sim.last<prior[2]+.12):
            # A quick power-to-brake movement can outrun the HUD. A return
            # to Coast only counts as progress if we measured power first.
            initial=sim.read(name)
            if type(initial) not in (int,float) or not isfinite(initial):
                self.notice(i,'Controleer')
                return
            if (self.stopping or not sim.valid() or sim.snapshot.get('_id')!=vehicle
                    or self.cancel_before>start or not active_game()):return
        intermediate=None
        if (train=='ÖBB 4024' and name=='BrakeValve'
                and (initial,value) in ((.5,0),(0,.5))):
            # The 4024 can stop at Release between Hold and Drive.
            intermediate=.25
        if name=='TrainBrake' and train in handles.VALVE_STOPS:
            # The CTC-5 can stop at Suppression when leaving Handle Off.
            sup,off=handles.VALVE_STOPS[train]
            levels=sim.snapshot.get('_handles',{}).get(name,())
            if levels and value==levels[-1] and initial is not None and abs(initial-off)<.061:
                intermediate=sup
        if name=='Reverser' and train in ('CTC-3','CTC-5') and initial==1:
            # Key Out to Neutral may stop at Forward on the way.
            levels=sim.snapshot.get('_special',{}).get(name,())
            if len(levels)==4 and value==levels[1]:intermediate=levels[2]
        sim.set(name,value)
        if name=='Reverser' and train=='CTC-5' and intermediate is None:
            # Power locks the selector in this cab. See Sim.settle_power.
            time.sleep(.095)
            actual=sim.read(name)
            if (abs(actual-value)>.002 and abs(sim.read('Throttle'))<.001
                    and abs(sim.read('speed'))<.08 and not self.stopping and sim.valid()
                    and sim.snapshot.get('_id')==vehicle and self.cancel_before<=start and active_game()):
                sim.settle_power()
                time.sleep(.12)
                if (self.stopping or not sim.valid() or sim.snapshot.get('_id')!=vehicle
                        or self.cancel_before>start or not active_game()):return
                sim.set(name,value)
                time.sleep(.095)
                actual=sim.read(name)
            if abs(actual-value)>.002:self.notice(i,'Controleer')
            return
        released={'RVM_TTC_BR146_C':(('TrainBrake',.1),('DynamicBrake',.1)),
                  'RVM_KAH_DB_ICE3M_EndCar-0_C':(('TrainBrake',0.),)}.get(sim.snapshot.get('class'))
        if (train in ('146 TTC','ICE 3M') and name=='Throttle' and initial==0 and value>.1 and released):
            # A preset from Off can leave this handle at Min (zero effort).
            # Continue once only for a fresh request on a released locomotive.
            self.targets.pop(name,None)
            time.sleep(.08)
            actual=sim.read(name)
            def at(reading,expected):
                return type(reading) in (float,int) and abs(reading-expected)<.001
            if at(actual,.1):
                if (value not in sim.snapshot.get('_handles',{}).get(name,())
                        or sim.snapshot.get('_id')!=vehicle or self.stopping or not sim.valid()
                        or not active_game() or self.cancel_before>start or not self.pending.empty()
                        or sim.read('lock') is not False
                        or not all(at(sim.read(brake),free) for brake,free in released)
                        or not at(sim.read(name),.1)
                        or sim.snapshot.get('_id')!=vehicle or self.stopping or not sim.valid()
                        or not active_game() or self.cancel_before>start or not self.pending.empty()
                        or time.perf_counter_ns()-start>450_000_000):
                    self.notice(i,'Controleer')
                    return
                sim.set(name,value)
                time.sleep(.075)
                actual=sim.read(name)
            if not at(actual,value) or sim.snapshot.get('_id')!=vehicle:
                self.notice(i,'Controleer')
                return
        if (train=='766 TTC' and name=='Cabine' and initial==1 and value==0
                and sim.snapshot.get('class')=='RVM_TTC_Doppelstock_766pbzfa_C'):
            # Cab -> Desk can stop at Off. Continue only on a measured
            # centre detent, with the original driver still in control.
            self.targets.pop(name,None)
            time.sleep(.095)
            actual=sim.read(name)
            if actual==.5:
                if (self.stopping or not sim.valid() or sim.snapshot.get('_id')!=vehicle
                        or self.cancel_before>start or not active_game()):return
                sim.set(name,value)
                time.sleep(.09)
                actual=sim.read(name)
            if actual!=value or sim.snapshot.get('_id')!=vehicle:
                self.notice(i,'Controleer')
                return
        if name in ('Valve363','Power363'):
            # These levers move one detent per command. A single request for
            # service from Running would stay at a neutral position, and Off
            # from Hold would stay at run down.
            gates=(.25,.41,.57,.73) if name=='Valve363' else (0.,.33,.67,1.)
            previous=initial
            self.targets.pop(name,None)
            for attempt in range(len(gates)):
                time.sleep(.075)
                actual=sim.read(name)
                if type(actual) not in (float,int):break
                if abs(actual-value)<.008:return
                if (attempt==len(gates)-1 or type(previous) not in (float,int)
                        or not any(abs(actual-v)<.008 for v in gates)
                        or not (previous+.005<actual<value or previous-.005>actual>value)):break
                if (self.stopping or not sim.valid() or sim.snapshot.get('_id')!=vehicle
                        or self.cancel_before>start or not active_game()):return
                previous=actual
                sim.set(name,value)
            self.notice(i,'Controleer')
            return
        if train in ('802 ×5','802 ×9','SNG 3') and name=='CombinedHandle' and value<=0:
            # Both cabs can stop at the edge of the continuous brake band.
            # The -.89 input is distinct from full service at -.90.
            # Retry only on measured progress through a known detent.
            previous=initial
            gates=(0.,-.1,-.89) if train=='SNG 3' else (.25,0.,-.25,-.26,-.89)
            self.targets.pop(name,None)
            for attempt in range(len(gates)+1):
                time.sleep(.075)
                actual=sim.read(name)
                if type(actual) not in (float,int):break
                if abs(actual-value)<.001:
                    self.targets[name]=(vehicle,value,time.monotonic())
                    return
                if (attempt==len(gates) or type(previous) not in (float,int)
                        or not -.901<=previous<=1.001
                        or value not in sim.snapshot.get('_handles',{}).get(name,())
                        or not any(abs(actual-v)<.001 for v in gates)
                        or not (previous+.005<actual<value or previous-.005>actual>value)):break
                if stationary:
                    speed=sim.read('speed')
                    if type(speed) not in (int,float) or not abs(speed)<=.08:
                        self.notice(i,'Sta stil')
                        return
                if (self.stopping or not sim.valid() or sim.snapshot.get('_id')!=vehicle
                        or self.cancel_before>start or not active_game()):return
                previous=actual
                sim.set(name,value)
            self.notice(i,'Controleer')
            return
        # A long application on the 1972 stock can stop at the first EP
        # brake notch. Never step into Lap, Service, Emergency or Shutdown.
        tube_ep=(train=='LU 1972' and name=='CombinedHandle'
                 and type(initial) in (float,int) and initial>value
                 and -.4444<=value<0 and value in sim.snapshot.get('_handles',{}).get(name,()))
        if tube_ep or (train in ('BR 143','BR 111','153 PRM','153 Lite','GWR 150/2','TfW 150/2') and name=='TrainBrake'):
            # Some valves advance only to the next notch on a long throw.
            # A second write is allowed only after measured progress toward
            # the same command, inside the calibrated service range.
            steps=sim.snapshot.get('_handles',{}).get(name,())
            def brake_detent(reading):
                if type(reading) in (float,int):
                    return next((v for v in steps if abs(reading-v)<.012),None)
            previous=brake_detent(initial)
            try:
                for _ in steps:
                    time.sleep(.07)
                    actual=brake_detent(sim.read(name))
                    if actual is None or value not in steps:
                        break
                    if actual==value:
                        if train=='BR 111' and value==.1 and not self.release_111(vehicle,start):
                            break
                        self.targets[name]=(vehicle,value,time.monotonic())
                        return
                    if previous is None or not (previous>actual>value or previous<actual<value):
                        break
                    if (self.stopping or not sim.valid() or sim.snapshot.get('_id')!=vehicle
                            or self.cancel_before>start or not active_game()):return
                    previous=actual
                    sim.set(name,value)
            except (SimError,KeyError,TypeError):
                pass
            self.notice(i,'Controleer')
            self.targets.pop(name,None)
            return
        if intermediate is not None:
            time.sleep(.09)
            actual=sim.read(name)
            if abs(actual-intermediate)<.015:
                if name=='BrakeValve' and (sim.read('BrakeHandle')!=1
                        or not self.talent_active() or sim.read('MasterKey')!=1
                        or not .09<=sim.read('CombinedHandle')<=.115):
                    self.notice(i,'Controleer')
                    return
                if (self.stopping or not sim.valid() or sim.snapshot.get('_id')!=vehicle
                        or self.cancel_before>start or not active_game()
                        or not abs(sim.read('speed'))<=.08
                        or (name=='Reverser' and abs(sim.read('Throttle'))>.01)
                        or sim.snapshot.get('_id')!=vehicle or self.cancel_before>start):return
                sim.set(name,value)
                time.sleep(.09)
                actual=sim.read(name)
            if abs(actual-value)>.02:
                self.notice(i,'Controleer')
                self.targets.pop(name,None)
                return
        power_off=(train in ('BR 143','ICE 3M','ICE T','DB 766','766 TTC','BR 146.2','146 TTC','BR 185.2','BR 185.5','ÖBB 1116')
                   and name=='Throttle' and value==0)
        talent_brake=(train in ('BR 425','ÖBB 4024') and name=='CombinedHandle'
                      and .1<=value<=.405 and type(initial) in (float,int) and initial>=.49)
        talent_release=(train in ('BR 425','ÖBB 4024') and name=='CombinedHandle'
                        and value==.5 and type(initial) in (float,int) and .09<=initial<=.381)
        talent_idle=(train in ('BR 425','ÖBB 4024') and name=='CombinedHandle'
                     and value==.5 and type(initial) in (float,int) and initial>.60)
        if talent_brake or talent_release or talent_idle:
            # The 4024 can stop at Min power before Coast. From traction
            # the 425 can then stop at Coast and Min Brake. Never select 0.
            try:
                time.sleep(.075)
                actual=sim.read(name)
                gates=[]
                if initial>.60:gates.append((.589,.591))
                if talent_brake and initial>.58:gates.append((.496,.504))
                if value<=.38 or talent_release:gates.append((.4009,.4101))
                for lower,upper in gates:
                    if not lower<=actual<=upper:continue
                    if stationary:
                        speed=sim.read('speed')
                        if not isfinite(speed) or abs(speed)>.08:
                            self.notice(i,'Sta stil')
                            return
                    if (self.stopping or not sim.valid() or sim.snapshot.get('_id')!=vehicle
                            or self.cancel_before>start or not active_game()):return
                    sim.set(name,value)
                    time.sleep(.075)
                    actual=sim.read(name)
                confirmed=isfinite(actual) and abs(value-actual)<=.016
            except (SimError,KeyError,TypeError):
                confirmed=False
            if not confirmed:
                self.notice(i,'Controleer')
                self.targets.pop(name,None)
                return
            self.targets[name]=(vehicle,value,time.monotonic())
            return
        if (power_off or (train=='BR 111' and name=='Reverser') or
                (train=='XC 220' and (name in ('Reverser','MasterKey') or
                 (name=='CombinedHandle' and value<=handles.VOYAGER_MIN_BRAKE)))):
            time.sleep(.075)
            try:
                actual=sim.read(name)
                if power_off:
                    # These German handles can stop at Min on the way to Off.
                    if train=='BR 143':
                        steps=sim.snapshot.get('_handles',{}).get('Throttle',())
                        gated=(len(steps)>2 and initial is not None and initial>.11 and
                               ((steps[1]==.075 and .0499<=actual<=.1001)
                                or (steps[1]==.1 and abs(actual-.1)<.005)))
                    else:
                        gated=(initial is not None and initial>.105 and abs(actual-.1)<.005)
                else:
                    gated=(name=='CombinedHandle' and value<handles.VOYAGER_MIN_BRAKE
                           and initial is not None and value<initial
                           and abs(actual-handles.VOYAGER_MIN_BRAKE)<.01)
                if gated:
                    if stationary:
                        speed=sim.read('speed')
                        if not isfinite(speed) or abs(speed)>.08:
                            self.notice(i,'Sta stil')
                            return
                    if (self.stopping or not sim.valid() or sim.snapshot.get('_id')!=vehicle
                            or self.cancel_before>start or not active_game()):return
                    sim.set(name,value)
                    time.sleep(.065)
                    actual=sim.read(name)
                confirmed=(type(actual) in (float,int) and isfinite(actual)
                           and abs(value-actual)<=.025 and sim.snapshot.get('_id')==vehicle)
            except (SimError,KeyError,TypeError):
                confirmed=False
            if not confirmed:
                self.notice(i,'Controleer')
                self.targets.pop(name,None)
                return
        self.targets[name]=(vehicle,value,time.monotonic())

    def icm_release(self,i,vehicle):
        """Rem 7 to Rem los can stop at Rem 6 on the ICMm."""
        sim=self.sim
        name='TrainBrake'
        start=time.perf_counter_ns()
        self.targets.pop(name,None)

        def current():
            return (not self.stopping and sim.valid() and sim.snapshot.get('_id')==vehicle
                    and sim.profile['icm'] and not sim.snapshot.get('pin')
                    and active_game() and self.cancel_before<=start)

        try:
            initial=sim.read(name)
            if not current():return
            if not isfinite(initial) or initial>.94:
                self.notice(i,'Controleer')
                return
            sim.set(name,.3)
            time.sleep(.08)
            if not current() or not self.pending.empty():return
            actual=sim.read(name)
            if abs(initial-.8)<.001 and abs(actual-.735)<.001:
                if sim.read('pin')!=0 or not current() or not self.pending.empty():return
                # Another control may have moved the brake during the pin check.
                actual=sim.read(name)
                if abs(actual-.735)<.001:
                    last=sim.snapshot.get(name)
                    if not (abs(last-.8)<.001 or abs(last-.735)<.001):return
                    if not current() or not self.pending.empty():return
                    sim.set(name,.3)
                    time.sleep(.08)
                    actual=sim.read(name)
            if not current() or not self.pending.empty():return
            if abs(actual-.3)<.001:
                self.targets[name]=(vehicle,.3,time.monotonic())
                return
        except (SimError,KeyError,TypeError):
            pass
        self.notice(i,'Controleer')

    def hsp46_direction(self,i,goal,levels,vehicle):
        """TSW locks the selector when the reverser handle is inserted in
        neutral. Choose the direction with the handle out, then insert it."""
        sim=self.sim
        start=time.perf_counter_ns()
        if levels!=(0,.5,1) or goal not in levels:return
        def ready():
            return (not self.stopping and sim.valid() and sim.snapshot.get('_id')==vehicle
                    and self.cancel_before<=start and active_game()
                    and abs(sim.read('Throttle'))<.005 and abs(sim.read('speed'))<.08)
        def select():
            sim.set('Reverser',goal)
            time.sleep(.095)
            return abs(sim.read('Reverser')-goal)<.002
        try:
            if sim.read('MasterKey')!=1:
                self.notice(i,'Sleutel')
                return
            if not abs(sim.read('Throttle'))<.005:
                self.notice(i,'Eerst nul')
                return
            if not abs(sim.read('speed'))<.08:
                self.notice(i,'Sta stil')
                return
            current=sim.read('Reverser')
            if abs(current-goal)<.002:return
            if not ready():return
            self.targets.pop('Reverser',None)
            locked=abs(current-.5)<.002 and sim.read('DirectionEnabled') is not True
            if not locked and select():return
            if not ready():return
            sim.set('MasterKey',0)
            try:
                for _ in range(10):
                    time.sleep(.095)
                    if sim.read('DirectionEnabled') is True:break
                done=ready() and select()
            finally:
                # Without the handle the cab is inactive. Always put it back.
                sim.set('MasterKey',1)
            time.sleep(.095)
            if (done and sim.read('MasterKey')==1
                    and abs(sim.read('Reverser')-goal)<.002):return
        except (SimError,KeyError,TypeError):
            pass
        self.notice(i,'Controleer')

    def voyager(self,i,action,vehicle):
        """Check the selected detent without moving the brake for a key or direction request."""
        sim=self.sim
        start=time.perf_counter_ns()
        op,name,value=action[:3]
        d=sim.snapshot
        required=handles.VOYAGER_MAX_BRAKE if name=='MasterKey' or op=='voyager_max' else handles.VOYAGER_MIN_BRAKE
        if name=='Reverser':
            if op!='set' or value not in d.get('_special',{}).get('Reverser',()):return
        elif name=='MasterKey':
            if op not in ('set','step') or name not in d.get('_special',{}):return
        elif op not in ('voyager_min','voyager_max') or name!='CombinedHandle' or value!=required:return
        if required not in d.get('_handles',{}).get('CombinedHandle',()):
            self.notice(i,'Geen stand')
            return
        try:
            if (name=='Reverser' or op=='voyager_min') and sim.read('MasterKey')!=1:
                self.notice(i,'Sleutel')
                return
            current=sim.read('CombinedHandle')
            if not isfinite(current):
                self.notice(i,'Geen stand')
                return
            if current<handles.VOYAGER_MAX_BRAKE-.02:
                self.notice(i,'Noodrem')
                return
            if name in ('Reverser','MasterKey') and abs(current-required)>=.01:
                self.notice(i,'Max. rem' if name=='MasterKey' else 'Min. rem')
                return
            if name=='MasterKey':
                if sim.read('Reverser')!=1:
                    self.notice(i,'Richting')
                    return
                if op=='step':
                    key=sim.read('MasterKey')
                    if key not in (0,1):
                        self.notice(i,'Controleer')
                        return
                    value=1-key
            if current>.01:
                self.notice(i,'Eerst nul')
                return
            speed=sim.read('speed')
            if not isfinite(speed) or abs(speed)>.08:
                self.notice(i,'Sta stil')
                return
        except (SimError,KeyError,TypeError):
            self.notice(i,'Controleer')
            return
        if (self.stopping or not sim.valid() or sim.snapshot.get('_id')!=vehicle
                or self.cancel_before>start or not active_game()):return
        self.position(i,name,value,vehicle,stationary=True)

    def perform(self,i,action,vehicle):
        op,*args=action
        sim=self.sim
        d=sim.snapshot
        name=args[0] if args else ''
        observed=None
        if name in ('TrainBrake','CombinedHandle') and op in ('brake_reset','set','step'):
            limit=handles.service_end(sim.profile,d,name)
            if limit is None:
                if op=='brake_reset':return
            else:
                # The lever may have entered emergency after rendering or pickup.
                # Only an explicit release step may leave it, at full service.
                start=time.perf_counter_ns()
                try:
                    value=sim.read(name)
                    if type(value) not in (int,float) or not isfinite(value):
                        self.notice(i,'Geen stand')
                        return
                except (KeyError,SimError,TypeError):
                    self.notice(i,'Controleer')
                    return
                if (self.stopping or not sim.valid() or sim.snapshot.get('_id')!=vehicle
                        or self.cancel_before>start or not active_game()):return
                observed=value
                was_emergency=handles.needs_brake_reset(sim.profile,d,name)
                now_emergency=handles.beyond_service(name,limit,value)
                if op=='brake_reset' or was_emergency or now_emergency:
                    self.targets.pop(name,None)
                    if was_emergency and now_emergency and action==('brake_reset',name,limit):
                        self.position(i,name,limit,vehicle,observed=observed)
                    else:self.notice(i,'Noodrem' if now_emergency else 'Controleer')
                    return
        if op=='shared_brake':
            # Never cross from power to braking, or vice versa, on a stale
            # dashboard reading. One deliberate press per dynamic brake step.
            if name!='Throttle' or len(args)!=2 or args[1] not in (-1,0,1):return
            start=time.perf_counter_ns()
            steps=handles.shared_brake(d)
            if not steps or d.get('_id')!=vehicle:return
            self.targets.pop(name,None)
            current=sim.read(name)
            pos=handles.brake_index(steps,current)
            if pos is None and sim.profile['short']=='ALP-46':
                pos=handles.brake_index(steps,current,sim.read('PowerNotch'))
                if pos!=handles.brake_index(steps,d.get('Throttle'),d.get('PowerNotch')):
                    self.notice(i,'Controleer')
                    return
            if pos is None:
                self.notice(i,'Eerst nul' if type(current) in (float,int) and current>steps[0] else 'Geen stand')
                return
            goal=0 if args[1]==0 else max(0,min(len(steps)-1,pos+args[1]))
            if goal==pos:return
            if sim.profile['short'] in handles.SETUP_NEEDS_DIRECTION and pos==0:
                # These cabs lock the move from Idle to Setup in Neutral.
                # Releasing an already applied brake must remain possible.
                try:
                    direction=sim.read('Reverser')
                    if type(direction) not in (int,float) or direction not in (-1,1):
                        self.notice(i,'Richting')
                        return
                    if handles.brake_index(steps,sim.read(name))!=pos:
                        self.notice(i,'Eerst nul')
                        return
                except (KeyError,SimError,TypeError):
                    self.notice(i,'Controleer')
                    return
            if (self.stopping or not sim.valid() or sim.snapshot.get('_id')!=vehicle
                    or handles.shared_brake(sim.snapshot)!=steps
                    or self.cancel_before>start or not active_game()):return
            try:
                sim.set(name,steps[goal])
            except SimError as exc:
                # The game can drop a write between brake notches. Only
                # retry the same absolute brake command from the same notch.
                # Idle, power, an uncalibrated reading or motion cancel it.
                ac=sim.profile['short']=='AC4400'
                if (str(exc) not in ('ConnectionAbortedError','RemoteDisconnected',
                                     'ConnectionResetError','IncompleteRead','TimeoutError')
                        or (not ac and sim.profile['short'] not in handles.LAP_BRAKES)
                        or not pos or not goal
                        or handles.brake_index(steps,current)!=pos):raise
                if ac and (not abs(sim.read('LocoBrake')-1)<.002 or sim.read('Reverser') not in (-1,1)):raise
                if (sim.read('class')!=vehicle[1] or sim.read('vehicle')!=vehicle[2]
                        or not abs(sim.read('speed'))<.03
                        or not abs(sim.read('TrainBrake')-.6)<.002
                        or sim.read('PowerNotch')!=-pos
                        or handles.brake_index(steps,sim.read(name))!=pos
                        or self.stopping or not sim.valid() or sim.snapshot.get('_id')!=vehicle
                        or handles.shared_brake(sim.snapshot)!=steps
                        or self.cancel_before>start or not active_game()):raise
                sim.set(name,steps[goal])
            return
        if name=='Throttle' and german_cabs.invalid_selector(d):
            self.notice(i,'Geen stand')
            return
        if name=='BrakeRocker':
            if (sim.profile['short']!='66 TTC' or d.get('_special',{}).get(name)!=(-1,0,1)
                    or action not in (('set',name,0),('hold',name,-1,0),('hold',name,1,0))):return
            if op=='set':
                for held,(role,_,_) in list(self.active.items()):
                    if role==name:self.release(held)
                if sim.snapshot.get('_id')!=vehicle:return
        if name=='DynamicBrake' and not sim.profile['icm']:
            steps=d.get('_special',{}).get(name,())
            valid_step=op=='step' and args[1]==steps and args[2] in (-1,1) and not args[3]
            if not steps or not (valid_step or (op=='set' and args[1]==steps[0])):return
            start=time.perf_counter_ns()
            try:
                # The 766 has a separate emergency notch outside this range.
                # A stale command must never move a lever out of that notch.
                current=sim.read(name)
                if type(current) not in (int,float) or not any(abs(current-v)<.015 for v in steps):
                    self.notice(i,'Geen stand')
                    return
            except (SimError,KeyError,TypeError):
                self.notice(i,'Controleer')
                return
            if (self.stopping or not sim.valid() or sim.snapshot.get('_id')!=vehicle
                    or self.cancel_before>start or not active_game()):return
            if valid_step:
                index=max(0,min(len(steps)-1,closest(current,steps)+args[2]))
                self.position(i,name,steps[index],vehicle)
            else:self.position(i,name,steps[0],vehicle)
            return
        if name in STATIONARY or name in ('Y','U','W','S','CTRL+W','CTRL+SHIFT+W',
            'CTRL+C','CTRL+SHIFT+C','CTRL+ENTER','SHIFT+ENTER') or op in ('setup','enable_atb','tube_brake','valve','arrow','voyager_min','voyager_max'):
            speed=d.get('speed')
            if type(speed) not in (int,float) or not isfinite(speed):
                self.notice(i,'Geen km/h')
                return
            if abs(speed)>.12:
                self.notice(i,'Sta stil')
                return
        if 64<=i<80 and (name in ('MasterKey','Reverser','TubeKey','TubeDirection','ArrowPlug') or op=='arrow'):
            # A TSC-X selector can wait behind a slow preceding command.
            # Recheck both the dashboard and the train before changing ends.
            start=time.perf_counter_ns()
            if not abs(d['speed'])<.04:
                self.notice(i,'Sta stil')
                return
            current=sim.read('speed')
            if type(current) not in (int,float) or not abs(current)<.04:
                self.notice(i,'Sta stil')
                return
            if (self.stopping or not sim.valid() or sim.snapshot.get('_id')!=vehicle
                    or self.cancel_before>start or not active_game()):return
        if sim.profile['short']=='8F TTC' and name=='Reverser':
            start=time.perf_counter_ns()
            if (op!='set' or len(action)!=3 or action[2] not in handles.STEAM_CUTOFF
                    or d.get('_nodes',{}).get(name)!='Reverser_RailDriver'
                    or d.get('_special',{}).get(name)!=handles.STEAM_CUTOFF):return
            goal=action[2]
            try:
                # The engine's generic HUD direction stays inactive even
                # when the winding wheel shows Forwards. Read the wheel itself.
                if sim.read('SteamEnabled') is not True:
                    self.notice(i,'Geblokkeerd')
                    return
                for field,needed,msg in (('Throttle',0,'Eerst nul'),('TrainBrake',1,'Dienstrem'),
                                          ('SteamBrakeInput',1,'Locrem')):
                    actual=sim.read(field)
                    if type(actual) not in (float,int) or not abs(actual-needed)<.002:
                        self.notice(i,msg)
                        return
                angle=steam_cab.wheel(sim.read('SteamWheel'))
                if angle is None:
                    self.notice(i,'Controleer')
                    return
                if abs(angle)>=.5 and angle*goal<0:
                    self.notice(i,'Eerst nul')
                    return
                if goal not in (-1,0,1) and goal not in (
                        steam_cab.wheel_target(angle,-1),steam_cab.wheel_target(angle,1)):
                    self.notice(i,'Controleer')
                    return
                speed=sim.read('speed')
                if type(speed) not in (int,float) or not abs(speed)<.04:
                    self.notice(i,'Sta stil')
                    return
                if (self.stopping or not sim.valid() or sim.snapshot.get('_id')!=vehicle
                        or self.cancel_before>start or not active_game()):return
                sim.set(name,goal)
                for _ in range(2):
                    time.sleep(.095)
                    if (self.stopping or not sim.valid() or sim.snapshot.get('_id')!=vehicle
                            or self.cancel_before>start or not active_game()):return
                    after=steam_cab.wheel(sim.read('SteamWheel'))
                    if after is not None:
                        if abs(after-goal*75)<(.5 if not goal else 1.05):
                            sim.changed(True)
                            return
                        # A full wheel throw takes several seconds. Keep
                        # the worker free for the brakes while the wheel turns.
                        if (min(angle,goal*75)<after<max(angle,goal*75)
                                and abs(sim.read(name)-goal)<.001):
                            sim.changed(True)
                            return
            except (SimError,KeyError,TypeError):
                pass
            self.notice(i,'Controleer')
            return
        if sim.profile['short']=='XC 220' and (name in ('Reverser','MasterKey') or op in ('voyager_min','voyager_max')):
            self.voyager(i,action,vehicle)
            return
        if name in steam_cab.ROLES:
            # The automatic fireman and manual cab controls can both move
            # valves between frames. Never apply a step to a stale position.
            if (op!='set' or len(action)!=3 or sim.profile['short']!='8F TTC'
                    or name not in sim.confirmed):return
            start=time.perf_counter_ns()
            try:
                goal=args[1]
                if not steam_cab.valid_position(d,name,goal,sim.read(name)):
                    self.notice(i,'Controleer')
                    return
                if (self.stopping or not sim.valid() or sim.snapshot.get('_id')!=vehicle
                        or self.cancel_before>start or not active_game()):return
                sim.set(name,goal)
                time.sleep(.095)
                if abs(sim.read(name)-goal)<.002:return
            except (SimError,KeyError,TypeError):
                pass
            self.notice(i,'Controleer')
            return
        if name=='Bell':
            start=time.perf_counter_ns()
            node=protection.bell(sim.profile['short'],d['_id'][3])
            if (not node or d.get('_nodes',{}).get(name)!=node or op!='set'
                    or d.get('_special',{}).get(name)!=(0,1) or args[1] not in (0,1)
                    or d.get('BellState')!=1-args[1]):return
            def same_cab():
                return sim.valid() and sim.snapshot.get('_id')==vehicle and sim.identity==vehicle
            try:
                # Press a momentary switch, check the latched output. Horn use
                # or a second tap can change the output between display frames.
                if name not in sim.springs:raise SimError('Bel')
                value=sim.read('BellState')
                if value==args[1]:return
                if value!=1-args[1]:raise SimError('Bel')
                # The NJT cab car retains the switch input in the On position.
                # The ALP locomotives return the input to zero for both states.
                if sim.read(name) not in (0,value):raise SimError('Bel')
                if sim.read('BellPressed') not in (False,0):raise SimError('Bel')
                if (self.stopping or not same_cab() or self.cancel_before>start or not active_game()):return
                try:
                    sim.set(name,1,'Interacting')
                    time.sleep(.075)
                    if (same_cab() and sim.read('BellState')==value and sim.read(name)==0
                            and self.cancel_before<=start and not self.stopping and active_game()):
                        try:
                            sim.set(name,1)
                            time.sleep(.075)
                        finally:
                            if same_cab():sim.set(name,0)
                finally:
                    if same_cab():
                        try:
                            sim.set(name,0,'Interacting')
                        except SimError:
                            # A lost reply can also mean the release succeeded.
                            # Only release again if our own contact is still down.
                            if not same_cab():raise
                            pressed=sim.read('BellPressed')
                            if pressed is True and same_cab():
                                sim.set(name,0,'Interacting')
                            elif pressed is not False:raise
                # The latched output and the returning button can settle on
                # different frames. Recheck feedback without pressing again.
                for _ in range(2):
                    time.sleep(.085)
                    if not same_cab():return
                    if (sim.read('BellState')==args[1] and sim.read(name) in (0,args[1])
                            and sim.read('BellPressed') in (False,0)):return
            except (SimError,KeyError,TypeError):
                pass
            self.notice(i,'Controleer')
            return
        if name=='USCutInButton':
            train=sim.profile['short']
            service={'CTC-5':.65,'NJT ML':.6,'ALP-45DP':.6,'ALP-46':.6}.get(train)
            node={'ALP-45DP':'BrakesCutIn','ALP-46':'BrakeCutIn_B' if vehicle[3]=='B' else 'BrakeCutIn'}.get(train,'BrakeCut-InButton')
            # The ALP-46 lever rests at .51 between power and electric brake.
            idle=(.51,.006) if train=='ALP-46' else (0,.005)
            if (action!=('hold',name,1,0) or service is None
                    or d.get('_special',{}).get(name)!=(1,0) or d.get('BrakeOut')!=1
                    or d.get('_nodes',{}).get(name)!=node):return
            start=time.perf_counter_ns()
            try:
                if not abs(sim.read('Throttle')-idle[0])<idle[1] or not abs(sim.read('TrainBrake')-service)<.002:
                    self.notice(i,'Dienstrem')
                    return
                if train in ('ALP-45DP','ALP-46'):
                    if not abs(sim.read('LocoBrake')-1)<.002:
                        self.notice(i,'Locrem')
                        return
                    if not abs(sim.read('Reverser')-.663)<.004 or sim.read('MasterKey')!=1:
                        self.notice(i,'Richting')
                        return
                if sim.read('BrakeOut')!=1 or sim.read(name)!=0:return
                if not abs(sim.read('speed'))<.04:
                    self.notice(i,'Sta stil')
                    return
            except (SimError,KeyError,TypeError):
                self.notice(i,'Controleer')
                return
            if (self.stopping or not sim.valid() or sim.snapshot.get('_id')!=vehicle
                    or self.cancel_before>start or not active_game()):return
        if name in ('USFreight','USLead'):
            train=sim.profile['short']
            binding=protection.freight_valves(train).get(name)
            current=d.get(name)
            goal=protection.freight_target(train,name,current)
            if (not binding or goal is None or action!=('set',name,goal)
                    or d.get('_nodes',{}).get(name)!=binding[0]
                    or d.get('_special',{}).get(name)!=binding[1]):return
            start=time.perf_counter_ns()
            idle,full=(.2,.6) if train=='AC4400' else (0,.65)
            try:
                # A raw 1 means Freight on these SD40-2s. On another valve
                # scale the same command could select Passenger instead.
                if train in ('SD40-2','SD40 TTC') and sim.read(name+'Max')!=binding[1][-1]:
                    self.notice(i,'Controleer')
                    return
                if (not abs(sim.read('Throttle')-idle)<.005
                        or not abs(sim.read('TrainBrake')-full)<.002):
                    self.notice(i,'Dienstrem')
                    return
                if not abs(sim.read('LocoBrake')-1)<.002:
                    self.notice(i,'Locrem')
                    return
                actual=sim.read(name)
                if actual!=current or protection.freight_target(train,name,actual)!=goal:return
                if not abs(sim.read('speed'))<.04:
                    self.notice(i,'Sta stil')
                    return
                if (self.stopping or not sim.valid() or sim.snapshot.get('_id')!=vehicle
                        or self.cancel_before>start or not active_game()):return
                sim.set(name,goal)
                time.sleep(.095)
                if sim.read(name)==goal:return
            except (SimError,KeyError,TypeError):
                pass
            self.notice(i,'Controleer')
            return
        if name in protection.US_START:
            # Only cut in or enable a single contact. Do not isolate a brake
            # or switch off control power, even after a double press.
            train=sim.profile['short']
            binding=protection.startup(train).get(name)
            if (not binding or action!=('set',name,1)
                    or d.get('_special',{}).get(name)!=binding[1]
                    or d.get('_nodes',{}).get(name)!=binding[0] or d.get(name)!=0):return
            start=time.perf_counter_ns()
            power='ArrowHandle' if train=='Arrow III' else 'Throttle'
            service={'HSP46':.7,'NJT ML':.6,'Rotem':.45,'Palm Cloud':.45,'AC4400':.6}.get(train,.65)
            idle=.2 if train=='AC4400' else 0
            try:
                if name=='USCabSetup':
                    direction=sim.read('Reverser')
                    if type(direction) not in (int,float) or direction!=0:
                        self.notice(i,'Stop + N')
                        return
                elif train in ('Rotem','Palm Cloud') and name in protection.TRI_RAIL_SWITCHES:
                    if d.get('USCabSetup')!=1 or sim.read('USCabSetup')!=1:
                        self.notice(i,'Cabine klaar')
                        return
                pos=sim.read(power)
                brake=sim.read('TrainBrake')
                if (type(pos) not in (int,float) or not abs(pos-idle)<(.205 if train=='Arrow III' else .005)
                        or type(brake) not in (int,float) or not abs(brake-service)<.002):
                    self.notice(i,'Dienstrem')
                    return
                if protection.freight_valves(train):
                    independent=sim.read('LocoBrake')
                    if type(independent) not in (int,float) or not abs(independent-1)<.002:
                        self.notice(i,'Locrem')
                        return
                if sim.read(name)!=0:return
                speed=sim.read('speed')
                if type(speed) not in (int,float) or not abs(speed)<.04:
                    self.notice(i,'Sta stil')
                    return
                if (self.stopping or not sim.valid() or sim.snapshot.get('_id')!=vehicle
                        or self.cancel_before>start or not active_game()):return
                sim.set(name,1)
                time.sleep(.075)
                if sim.read(name)==1:return
            except (SimError,KeyError,TypeError):
                pass
            self.notice(i,'Controleer')
            return
        if name=='DRASwitch':
            # Use the normal reminder button only. Never change DRA isolation.
            if op!='set' or d.get('_special',{}).get(name)!=(0,1) or args[1] not in (0,1):
                return
            start=time.perf_counter_ns()
            if not abs(sim.read('speed'))<.04:
                self.notice(i,'Sta stil')
                return
            goal=args[1]
            old=sim.read(name)
            if old==goal:return
            if old!=1-goal or self.stopping or not sim.valid() or sim.snapshot.get('_id')!=vehicle:
                self.notice(i,'Controleer')
                return
            if self.cancel_before>start or not active_game():return
            sim.set(name,goal)
            time.sleep(.075)
            if sim.read(name)!=goal:self.notice(i,'Controleer')
            return
        if name in ('TapChanger','PBC294','Valve363','Panel294','Choice294','Air294','Start294','Reset294',
                    'Power363','Reverser363','Panel363','Loco363'):
            start=time.perf_counter_ns()
            error=german_cabs.check_action(sim,action)
            if error:
                self.notice(i,error)
                return
            if (self.stopping or not sim.valid() or sim.snapshot.get('_id')!=vehicle
                    or self.cancel_before>start or not active_game()):return
            if name=='Air294':
                if abs(sim.read(name)-.5)<.001:return
                sim.set(name,.5)
                time.sleep(.15)
                if not abs(sim.read(name)-.5)<.001:self.notice(i,'Controleer')
                return
        if name=='EmergencyValve':
            if (sim.profile['short'] not in ('DB 766','766 TTC','BR 143','BR 111')
                    or d.get('_special',{}).get(name)!=(0,1)):return
            if action==('emergency','EmergencyValve'):
                self.targets.clear()
                german_cabs.cancel_hold(self.active,action)
                try:
                    # The red key only applies. Pressing again cannot release.
                    sim.set(name,1)
                finally:
                    for index,(held,_,_) in list(self.active.items()):
                        if held=='TapChanger':self.release(index)
                goal=1
            elif action==('set','EmergencyValve',0):
                start=time.perf_counter_ns()
                power_name,power=german_cabs.power_reference(d)
                brake=d.get('_handles',{}).get('TrainBrake')
                if not power or not brake or d.get(name)!=1:return
                if not abs(sim.read('speed'))<.04:
                    self.notice(i,'Sta stil')
                    return
                if not abs(sim.read(power_name)-power[0])<.01:
                    self.notice(i,'Eerst nul')
                    return
                if not abs(sim.read('TrainBrake')-brake[-1])<.015:
                    self.notice(i,'Max. rem')
                    return
                if sim.read(name)!=1 or not abs(sim.read('speed'))<.04:return
                if (self.stopping or not sim.valid() or sim.snapshot.get('_id')!=vehicle
                        or self.cancel_before>start or not active_game()):return
                goal=0
                sim.set(name,goal)
            else:return
            time.sleep(.095)
            if sim.snapshot.get('_id')==vehicle and sim.read(name)!=goal:
                self.notice(i,'Controleer')
            return
        if name in doors.BUTTONS:
            train=sim.profile['short']
            if (not isinstance(vehicle,tuple) or len(vehicle)!=4 or d.get('_id')!=vehicle
                    or name not in doors.controls(train,vehicle[3]) or action!=('hold',name,1,0)
                    or d.get('_special',{}).get(name)!=(1,0)):
                return
            start=time.perf_counter_ns()
            if name in doors.RELEASE:
                sides=doors.positions(train,vehicle[3],sim.read)
                locked=sim.read('DoorInterlock') is True and sides==(False,False)
                # On a sprinter the closed side stays available on the Doors page.
                # A quick second press on Rijden or TSC-X must not open it.
                stuck=(i in doors.PAGE_KEYS and train in doors.SPRINTERS and sides and any(sides)
                       and not sides[doors.RELEASE.index(name)])
                if not (locked or stuck):
                    self.notice(i,'Controleer')
                    return
            if name in doors.SIDED_CLOSE:
                sides=doors.positions(train,vehicle[3],sim.read)
                if not sides or not sides[doors.SIDED_CLOSE.index(name)]:
                    self.notice(i,'Controleer')
                    return
            if not abs(sim.read('speed'))<.04:
                self.notice(i,'Sta stil')
                return
            if (self.stopping or not sim.valid() or sim.snapshot.get('_id')!=vehicle
                    or self.cancel_before>start or not active_game()):return
        if name=='DoorSide':
            if (sim.profile['short']!='ÖBB 4024' or op!='set' or args[1] not in (0,.25,.75,1)
                    or d.get('_special',{}).get(name)!=(0,.25,.5,.75,1)):return
            start=time.perf_counter_ns()
            try:
                # Never turn an old close request into a new unlock.
                current=sim.read('DoorSide')
                if (current!=d.get('DoorSide') or current not in (0,.25,.5,.75,1)
                        or (args[1] in (.25,.75) and current not in (0,1))
                        or (args[1]==0 and current not in (.25,.5))
                        or (args[1]==1 and current not in (.5,.75))):
                    self.notice(i,'Controleer')
                    return
                if not abs(sim.read('speed'))<.04:
                    self.notice(i,'Sta stil')
                    return
                if (self.stopping or not sim.valid() or sim.snapshot.get('_id')!=vehicle
                        or self.cancel_before>start or not active_game()):return
                sim.set(name,args[1])
                time.sleep(.095)
                if sim.read(name)!=args[1]:self.notice(i,'Controleer')
            except (SimError,KeyError,TypeError):
                self.notice(i,'Controleer')
            return
        if name in ('BrakeHandle','BrakeValve'):
            # The 4024 needs a second, removable handle before Drive.
            required={'Reverser','MasterKey','CabEnable','BrakeHandle','BrakeValve'}
            steps=(0,1) if name=='BrakeHandle' else (0,.5)
            special=d.get('_special',{})
            if (sim.profile['short']!='ÖBB 4024' or op!='set' or not required.issubset(special)
                    or special[name]!=steps or args[1] not in steps):return
            start=time.perf_counter_ns()
            try:
                if sim.read('MasterKey')!=1 or not self.talent_active():
                    self.notice(i,'Stuurstand')
                    return
                if not .09<=sim.read('CombinedHandle')<=.115:
                    self.notice(i,'Max. rem')
                    return
                handle=sim.read('BrakeHandle')
                valve=sim.read('BrakeValve')
                if name=='BrakeHandle':
                    if handle!=1-args[1] or valve!=.5:
                        self.notice(i,'Hold')
                        return
                    if args[1]==0 and sim.read('Reverser')!=.5:
                        self.notice(i,'Richting')
                        return
                elif handle!=1 or valve not in (0,.25,.5):
                    self.notice(i,'Remhendel')
                    return
                if not abs(sim.read('speed'))<.08:
                    self.notice(i,'Sta stil')
                    return
            except (SimError,KeyError,TypeError):
                self.notice(i,'Controleer')
                return
            if (self.stopping or not sim.valid() or sim.snapshot.get('_id')!=vehicle
                    or self.cancel_before>start or not active_game()):return
            self.position(i,name,args[1],vehicle,stationary=True)
            return
        if name=='CabEnable' or (sim.profile['short']=='ÖBB 4024' and name in ('Reverser','MasterKey')):
            required={'Reverser','MasterKey','CabEnable'}
            if (sim.profile['short']!='ÖBB 4024' or not required.issubset(d.get('_special',{}))
                    or (name=='CabEnable' and (op!='set' or args[1] not in (.5,1)))):return
            start=time.perf_counter_ns()
            try:
                if not abs(sim.read('speed'))<.08:
                    self.notice(i,'Sta stil')
                    return
                if not .09<=sim.read('CombinedHandle')<=.51:
                    self.notice(i,'Eerst nul')
                    return
                if name!='Reverser' and not abs(sim.read('Reverser')-.5)<.015:
                    self.notice(i,'Richting')
                    return
                if name!='MasterKey' and sim.read('MasterKey')!=1:
                    self.notice(i,'Sleutel')
                    return
                enabled=sim.read('CabEnable')
                if (enabled not in (.5,1) or (name=='MasterKey' and enabled!=.5)
                        or (name=='Reverser' and args[1]!=.5 and not self.talent_active())):
                    self.notice(i,'Stuurstand')
                    return
            except (SimError,KeyError,TypeError):
                self.notice(i,'Controleer')
                return
            if (self.stopping or not sim.valid() or sim.snapshot.get('_id')!=vehicle
                    or self.cancel_before>start or not active_game()):return
        if name in ('Reverser','MasterKey') and d.get('_profile',{}).get('short') not in ('SNG 3','ICMm 3'):
            levels=d.get('_special',{}).get('Reverser',())
            power_name,power=german_cabs.power_reference(d)
            combined=d.get('_handles',{}).get('CombinedHandle')
            if ((not power and not combined)
                    or (power and not abs(d.get(power_name,99)-power[0])<=.01)
                    or (combined and d.get('CombinedHandle',99)>handles.neutral(d.get('class'))+.01)):
                self.notice(i,'Eerst nul')
                return
            if name=='Reverser' and 'MasterKey' in d.get('_special',{}) and not d.get('MasterKey'):
                self.notice(i,'Sleutel')
                return
            if name=='Reverser' and sim.profile['short']=='HSP46' and op=='set':
                self.hsp46_direction(i,args[1],levels,vehicle)
                return
            if name=='Reverser' and sim.profile['short'] in ('Rotem','Palm Cloud','GP38-2') and op=='set':
                # This handle can be inserted while the selector is still locked.
                # Query the live interlock again in case the last frame is stale.
                start=time.perf_counter_ns()
                if levels!=(-1,0,1) or args[1] not in levels:return
                try:
                    if sim.read('DirectionEnabled') is not True:
                        self.notice(i,'Geblokkeerd')
                        return
                    if not abs(sim.read('Throttle'))<.005 or sim.read('MasterKey')!=1:
                        self.notice(i,'Controleer')
                        return
                    if not abs(sim.read('speed'))<.08:
                        self.notice(i,'Sta stil')
                        return
                    if (self.stopping or not sim.valid() or sim.snapshot.get('_id')!=vehicle
                            or self.cancel_before>start or not active_game()):return
                    self.targets.pop(name,None)
                    sim.set(name,args[1])
                    time.sleep(.095)
                    if abs(sim.read(name)-args[1])<.002:return
                except (SimError,KeyError,TypeError):
                    pass
                self.notice(i,'Controleer')
                return
            parked=levels[3 if len(levels)==4 else 1] if levels else None
            if name=='MasterKey' and (parked is None or abs(d.get('Reverser',99)-parked)>.02):
                self.notice(i,'Richting')
                return
        if name=='BrakeCutIn':
            if (sim.profile['short'] not in ('DB 766','766 TTC','BR 143','BR 111') or op!='set'
                    or d.get('_special',{}).get(name)!=(0,1) or args[1] not in (0,1)):return
            start=time.perf_counter_ns()
            power_name,power=german_cabs.power_reference(d)
            brake=d.get('_handles',{}).get('TrainBrake')
            if not power or not brake:
                self.notice(i,'Controleer')
                return
            try:
                if not abs(sim.read(power_name)-power[0])<.01:
                    self.notice(i,'Eerst nul')
                    return
                if not abs(sim.read('TrainBrake')-brake[-1])<.015:
                    self.notice(i,'Max. rem')
                    return
                if not abs(sim.read('speed'))<.08:
                    self.notice(i,'Sta stil')
                    return
            except (SimError,KeyError,TypeError):
                self.notice(i,'Controleer')
                return
            if (self.stopping or not sim.valid() or sim.snapshot.get('_id')!=vehicle
                    or self.cancel_before>start or not active_game()):return
        if name=='ArrowPlug' and abs(d.get('ArrowHandle',1))>.02:
            self.notice(i,'Eerst nul')
            return
        if name=='CombinedHandle' and handles.tube_parked(d.get('_profile',{}),d) and op!='tube_brake':
            self.notice(i,'Opstart')
            return
        if name=='TrainBrake' and d.get('pin'):
            self.notice(i,'Rempen')
            return
        if name=='TrainBrake' and op!='hold':
            for index,(held,_,_) in list(self.active.items()):
                if held=='TrainBrake':self.release(index)
        if op=='key':
            if not tap(name):self.notice(i,'Open TSW')
        elif op=='press':
            # Handbrake wheels and starters only move while the key is down.
            names=key_down(name)
            if names is None:
                self.notice(i,'Open TSW')
                return
            now=time.monotonic()
            self.keys[i]=(names,vehicle,now+15,now)
        elif op=='pis':
            from pis import ready, TARGETS
            start=time.perf_counter_ns()
            def open_display():
                return (not self.stopping and self.cancel_before<=start and sim.valid()
                        and sim.snapshot.get('_id')==vehicle and sim.profile['short']=='SNG 3'
                        and ready(sim.snapshot) and sim.read('pis_screen') is True
                        and sim.read('pis_cursor') is True and sim.snapshot.get('_id')==vehicle)
            if name not in TARGETS or not open_display() or not display_press(name,open_display):
                self.notice(i,'Check PIS')
            else:sim.changed(True)
        elif op=='enable_atb':
            # Idempotent. Pressing ATB again should never isolate a working system.
            if d.get('ATBFuse',0)<.5:
                sim.set('ATBFuse',1)
            elif not d.get('atbrun') and (d.get('atbon') is False or d.get('atbcab') is False):
                self.notice(i,'Basis aan')
        elif op=='arrow':
            if name=='ArrowHandle':self.position(i,name,args[1],vehicle,direction=True)
        elif op=='valve':
            value=args[1]
            stops=(.8,) if sim.profile['short'] in handles.LAP_BRAKES else handles.VALVE_STOPS.get(sim.profile['short'],())
            if (name!='TrainBrake' or name not in d.get('_handles',{}) or
                value not in stops):return
            self.position(i,name,value,vehicle)
        elif op=='tube_brake':
            value=args[1]
            if (sim.profile['short']!='LU 1972' or value not in handles.TUBE_BRAKES
                    or name!='CombinedHandle' or name not in d.get('_handles',{})):return
            if value!=-1 and not d.get('TubeDeadman'):
                self.notice(i,'Dodeman')
                return
            self.position(i,name,value,vehicle)
            time.sleep(.09)
            if abs(sim.read(name)-value)>.02:self.notice(i,'Controleer')
        elif op=='set':
            if (name=='TrainBrake' and args[1]==.3 and sim.profile['icm']
                    and sim.profile['short']=='ICMm 3' and isinstance(d.get(name),(int,float))
                    and abs(d[name]-.8)<.001):
                self.icm_release(i,vehicle)
            else:
                self.position(i,name,args[1],vehicle,observed=observed)
                if (name in ('PBC294','Power363') and name in sim.springs and
                        any(held==name and owner==vehicle for held,_,owner in self.active.values())
                        and sim.snapshot.get('_id')==vehicle):
                    # A second key can explicitly select Hold before key-up.
                    # End the interaction without replaying the old rest value.
                    sim.set(name,0,'Interacting')
                german_cabs.cancel_hold(self.active,action)
        elif op=='step':
            name,values,delta,wrap=args
            current=d.get(name) if observed is None else observed
            # Repeated taps may arrive between two HUD samples. Advance from the last
            # command only until a newer sample for that control is available.
            target=self.targets.get(name)
            if target and target[0]==vehicle and time.monotonic()-target[2]<.85 and (
                    (name in ('Throttle','TrainBrake','CombinedHandle') and getattr(sim,'last',0)<target[2]+.12)
                    or (name not in ('Throttle','TrainBrake','CombinedHandle') and getattr(sim,'slow_sample',0)<target[2])):
                current=target[1]
            if current is None:current=sim.read(name)
            # A centre-off rocker has two equivalent on positions.
            if values==(.5,1) and name in sim.lamps and current<.1:current=1
            if name=='TrainBrake' and sim.profile['icm'] and current>.94:
                if delta<0:
                    sim.set(name,.8)
                    self.targets[name]=(vehicle,.8,time.monotonic())
                return
            # Fine adjustments must stay on the side of the lever that was
            # displayed at key-down, even after a queued crossing of coast.
            if len(values)>=76 and name in ('CombinedHandle','TrainBrake','Throttle'):
                if (observed is not None and not min(values)-.0001<=observed<=max(values)+.0001):
                    self.notice(i,'Controleer')
                    return
                if (type(current) not in (int,float) or not isfinite(current)
                        or not min(values)-.0001<=current<=max(values)+.0001):
                    self.notice(i,'Controleer')
                    return
            k=closest(current,values)+delta
            k=k%len(values) if wrap else max(0,min(len(values)-1,k))
            if abs(values[k]-current)<.001:return
            self.position(i,name,values[k],vehicle,observed=observed)
        elif op=='lights':
            sim.group(list(zip(LAMPS,LIGHTS[name])))
        elif op=='night':
            sim.group([('CabLight',0),('TrainLights',1),('GaugeLights',1),
                       ('GaugeLightDimmer',.3),('IndicatorBrightness',1)])
        elif op=='setup':
            if abs(d['speed'])>.12 or d['Throttle']>.03 or abs(d['Reverser']-.5)>.05:
                self.notice(i,'Stop + N')
                return
            # Keep the brake, direction, power handle and safety systems as found.
            groups=[[('MasterKey',1)],[('MainModeSelector',0)],
                    [('Compressor',1),('TrainVoltageSupply',1),('EPBrakeSwitch',1)],
                    list(zip(LAMPS,LIGHTS['front'])),[('TrainLights',1),('GaugeLights',1)]]
            started=time.perf_counter_ns()
            for group in groups:
                if (not active_game() or not sim.valid() or sim.snapshot.get('_id')!=vehicle
                        or self.cancel_before>started or self.stopping):
                    self.notice(i,'Afgebroken')
                    return
                changes=[(n,v) for n,v in group if abs(sim.snapshot.get(n,-1)-v)>.08]
                if changes:sim.group(changes)
            for _ in range(10):
                ok=all(abs(sim.snapshot.get(n,-1)-v)<.09 for group in groups for n,v in group)
                if ok or self.cancel_before>started:break
                time.sleep(.07)
            self.notice(i,'Basis aan' if ok else 'Controleer')
        elif op=='hold':
            name,down,rest=args
            # Two directions of one cab rocker must not release one another.
            nodes=getattr(sim,'nodes',{})
            if any(nodes.get(n,n)==nodes.get(name,name) for n,_,_ in self.active.values()):return
            if name=='Power363' and down==1.:
                # Run up is only reached from Hold.
                if abs(sim.read(name)-rest)>=.008:self.position(i,name,rest,vehicle)
                if (sim.snapshot.get('_id')!=vehicle or not abs(sim.read(name)-rest)<.008
                        or self.stopping or not sim.valid() or not active_game()):return
            self.active[i]=(name,rest,vehicle)
            if (name in SPRING and self.sim.profile['icm']) or name in self.sim.springs:
                sim.set(name,1,'Interacting')
                if sim.snapshot.get('_id')!=vehicle:
                    self.active.pop(i,None)
                    return
                if self.stopping or not sim.valid() or not active_game():
                    self.release(i)
                    return
            sim.set(name,down)
        elif op=='emergency':
            self.targets.clear()
            german_cabs.cancel_hold(self.active,action)
            if not sim.profile['icm']:
                tap('BACKSPACE')
                for index,(held,_,_) in list(self.active.items()):
                    if held in ('TapChanger','PBC294','Power363'):self.release(index)
                return
            try:
                for index,(held,_,_) in list(self.active.items()):
                    if held=='TrainBrake':
                        self.active.pop(index)
                        sim.set('TrainBrake',0,'Interacting')
                sim.group([('TrainBrake',1),('Throttle',0)])
                if sim.read('TrainBrake')>=.94:return
            except SimError:
                logging.warning('Noodrem niet bevestigd via API')
            try:
                if sim.read('TrainBrake')>=.94:return
            except SimError:pass
            if active_game():
                tap('BACKSPACE')
                self.notice(i,'Controleer')
