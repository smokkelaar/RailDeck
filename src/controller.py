"""Translate the key pressed into the selected cab action. All changes are user-driven."""
import logging
import queue
from itertools import count
from math import isfinite
import threading
import time
import handles
from simulator import SimError, closest, LAMPS, LIGHTS
from windows_io import active_game,tap,display_press

SPRING = {'DoorBuzzer','MCB','Pantograph','HandbrakeController','PassengerDoorsSelector','TrainBrake'}
STATIONARY = {'DeadManFuse','\\','SHIFT+\\','PZBSwitch','SifaSwitch','DSDSwitch','AWSSwitch','Reverser','MasterKey','MainModeSelector','CabDoorExt','PassengerDoorsSelector','ATBFuse',
              'UncoupleValve','UncouplePedal','BrakeKey','BrakeCutIn','HandbrakeController',
              'ParkApply','ParkRelease','BrakeTest','Cleaning','Dispatch','ArrowPlug',*handles.TUBE_SWITCHES}
class Control:
    def __init__(self,sim,notice):
        self.sim=sim
        self.notice=notice
        self.active={}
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

    def release(self,index):
        if index not in self.active:return
        name,rest,vehicle=self.active.pop(index)
        if self.sim.snapshot.get('_id')!=vehicle:return
        for attempt in range(2):
            try:
                try:self.sim.set(name,rest)
                finally:
                    if (name in SPRING and self.sim.profile['icm']) or name in self.sim.springs:self.sim.set(name,0,'Interacting')
                return
            except SimError:
                if attempt:
                    logging.warning('Loslaten %s niet bevestigd',name)
                    self.notice(index,'Controleer')
                time.sleep(.025)

    def release_all(self):
        for index in list(self.active): self.release(index)

    def process(self):
        while True:
            try:
                _,stamp,_,i,action,vehicle=self.pending.get(timeout=.1)
            except queue.Empty:
                if self.active and (not self.sim.valid() or not active_game()): self.release_all()
                continue
            try:
                op=action[0]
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
                if i in self.active:self.release(i)
            finally:self.pending.task_done()

    def position(self,i,name,value,vehicle,direction=False,stationary=False):
        """Retry a control once only when TSW reports a known intermediate detent."""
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
            gate=handles.guarded_power(sim.snapshot.get('class'))
            if gate:
                if not handles.in_power_range(gate,sim.read('Throttle')):
                    self.targets.pop(name,None)
                    self.notice(i,'Dyn. rem')
                    return
                if (self.stopping or not sim.valid() or sim.snapshot.get('_id')!=vehicle
                        or self.cancel_before>start or not active_game()):return
        initial=sim.snapshot.get(name)
        train=sim.profile['short']
        intermediate=None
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
        if intermediate is not None:
            time.sleep(.09)
            actual=sim.read(name)
            if abs(actual-intermediate)<.015:
                if (self.stopping or not sim.valid() or sim.snapshot.get('_id')!=vehicle
                        or self.cancel_before>start or not active_game()
                        or abs(sim.read('speed'))>.08
                        or (name=='Reverser' and abs(sim.read('Throttle'))>.01)
                        or sim.snapshot.get('_id')!=vehicle or self.cancel_before>start):return
                sim.set(name,value)
                time.sleep(.09)
                actual=sim.read(name)
            if abs(actual-value)>.02:
                self.notice(i,'Controleer')
                self.targets.pop(name,None)
                return
        power_off=train in ('ICE 3M','ICE T','DB 766','766 TTC') and name=='Throttle' and value==0
        if (power_off or (train=='SNG 3' and name=='CombinedHandle' and value<=0) or
                (train=='XC 220' and (name in ('Reverser','MasterKey') or
                 (name=='CombinedHandle' and value<=handles.VOYAGER_MIN_BRAKE)))):
            time.sleep(.075)
            try:
                actual=sim.read(name)
                if power_off:
                    # The ICE and 766 handles can stop at Min on the way to Off.
                    gated=(initial is not None and initial>.105 and abs(actual-.1)<.005)
                elif train=='XC 220':
                    gated=(name=='CombinedHandle' and value<handles.VOYAGER_MIN_BRAKE
                           and initial is not None and value<initial
                           and abs(actual-handles.VOYAGER_MIN_BRAKE)<.01)
                else:
                    gated=((value==0 and abs(actual+.1)<.021)
                           or (value<0 and abs(actual)<.021)
                           or (value<-.1 and abs(actual+.1)<.021))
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
                confirmed=isfinite(actual) and abs(value-actual)<=.025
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
        if name in STATIONARY or name in ('Y','U','W','S','CTRL+W','CTRL+SHIFT+W',
            'CTRL+C','CTRL+SHIFT+C','CTRL+ENTER','SHIFT+ENTER') or op in ('setup','enable_atb','tube_brake','valve','arrow','voyager_min','voyager_max'):
            if d.get('speed') is None or abs(d['speed'])>.12:
                self.notice(i,'Sta stil' if 'speed' in d else 'Geen km/h')
                return
        if sim.profile['short']=='XC 220' and (name in ('Reverser','MasterKey') or op in ('voyager_min','voyager_max')):
            self.voyager(i,action,vehicle)
            return
        if name in ('Reverser','MasterKey') and d.get('_profile',{}).get('short') not in ('SNG 3','ICMm 3'):
            levels=d.get('_special',{}).get('Reverser',())
            power=d.get('_handles',{}).get('Throttle')
            combined=d.get('_handles',{}).get('CombinedHandle')
            if ((not power and not combined)
                    or (power and abs(d.get('Throttle',99)-power[0])>.01)
                    or (combined and d.get('CombinedHandle',99)>handles.neutral(d.get('class'))+.01)):
                self.notice(i,'Eerst nul')
                return
            if name=='Reverser' and 'MasterKey' in d.get('_special',{}) and not d.get('MasterKey'):
                self.notice(i,'Sleutel')
                return
            parked=levels[3 if len(levels)==4 else 1] if levels else None
            if name=='MasterKey' and (parked is None or abs(d.get('Reverser',99)-parked)>.02):
                self.notice(i,'Richting')
                return
        if name=='BrakeCutIn':
            if (sim.profile['short'] not in ('DB 766','766 TTC') or op!='set'
                    or d.get('_special',{}).get(name)!=(0,1) or args[1] not in (0,1)):return
            start=time.perf_counter_ns()
            try:
                if not abs(sim.read('Throttle'))<.01:
                    self.notice(i,'Eerst nul')
                    return
                if not abs(sim.read('TrainBrake')-.8)<.015:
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
            else:self.position(i,name,args[1],vehicle)
        elif op=='step':
            name,values,delta,wrap=args
            current=d.get(name)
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
            k=closest(current,values)+delta
            k=k%len(values) if wrap else max(0,min(len(values)-1,k))
            if abs(values[k]-current)<.001:return
            self.position(i,name,values[k],vehicle)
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
            self.active[i]=(name,rest,vehicle)
            if (name in SPRING and self.sim.profile['icm']) or name in self.sim.springs:sim.set(name,1,'Interacting')
            sim.set(name,down)
        elif op=='emergency':
            self.targets.clear()
            if not sim.profile['icm']:
                tap('BACKSPACE')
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
