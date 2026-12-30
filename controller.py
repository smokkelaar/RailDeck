"""Translate the key pressed into the selected cab action. All changes are user-driven."""
import logging
import queue
import threading
import time
from simulator import SimError, closest, LAMPS, LIGHTS
from windows_io import active_game,tap

SPRING = {'DoorBuzzer','MCB','Pantograph','HandbrakeController','PassengerDoorsSelector','TrainBrake'}
STATIONARY = {'Reverser','MasterKey','MainModeSelector','CabDoorExt','PassengerDoorsSelector','ATBFuse',
              'UncoupleValve','UncouplePedal','BrakeKey','HandbrakeController'}
class Control:
    def __init__(self,sim,notice):
        self.sim=sim
        self.notice=notice
        self.active={}
        self.targets={}
        self.pending=queue.PriorityQueue()
        self.stopping=False
        self.cancel_before=0
        self.worker=threading.Thread(target=self.process,daemon=True,name='Bediening')
        self.worker.start()

    def queue(self,index,action,identity=None):
        now=time.monotonic_ns()
        if action[0]=='emergency':self.cancel_before=now
        self.pending.put((0 if action[0]=='emergency' else 1,now,index,action,identity or self.sim.snapshot.get('_id')))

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
                    if name in SPRING and self.sim.profile['icm']:self.sim.set(name,0,'Interacting')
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
                _,stamp,i,action,vehicle=self.pending.get(timeout=.1)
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
                if op!='emergency' and time.monotonic_ns()-stamp>850000000:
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

    def perform(self,i,action,vehicle):
        op,*args=action
        sim=self.sim
        d=sim.snapshot
        name=args[0] if args else ''
        if name in STATIONARY or name in ('Y','U','W','S','CTRL+W','CTRL+SHIFT+W',
            'CTRL+C','CTRL+SHIFT+C','CTRL+ENTER','SHIFT+ENTER') or op=='setup':
            if d.get('speed') is None or abs(d['speed'])>.12:
                self.notice(i,'Sta stil' if 'speed' in d else 'Geen km/h')
                return
        if name=='TrainBrake' and d.get('pin'):
            self.notice(i,'Rempen')
            return
        if name=='TrainBrake' and op!='hold':
            for index,(held,_,_) in list(self.active.items()):
                if held=='TrainBrake':self.release(index)
        if op=='key':
            if not tap(name):self.notice(i,'Open TSW')
        elif op=='enable_atb':
            # Idempotent. Pressing ATB again should never isolate a working system.
            if d.get('ATBFuse',0)<.5:
                sim.set('ATBFuse',1)
            elif not d.get('atbrun') and (d.get('atbon') is False or d.get('atbcab') is False):
                self.notice(i,'Basis aan')
        elif op=='set':
            sim.set(*args)
            self.targets[name]=(vehicle,args[1],time.monotonic())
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
            if name=='TrainBrake' and sim.profile['icm'] and current>.94:
                if delta<0:
                    sim.set(name,.8)
                    self.targets[name]=(vehicle,.8,time.monotonic())
                return
            k=closest(current,values)+delta
            k=k%len(values) if wrap else max(0,min(len(values)-1,k))
            if abs(values[k]-current)<.001:return
            sim.set(name,values[k])
            self.targets[name]=(vehicle,values[k],time.monotonic())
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
            started=time.monotonic_ns()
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
            if any(current[0]==name for current in self.active.values()):return
            self.active[i]=(name,rest,vehicle)
            if name in SPRING and self.sim.profile['icm']:sim.set(name,1,'Interacting')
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
