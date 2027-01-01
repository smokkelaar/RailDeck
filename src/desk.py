"""One shared model. A demo never constructs the TSW client or the keyboard worker."""
import logging
import time
import threading
from cab import build, fleet, TSC_MAP, normalized, axis_action, relative, ranges, has_loco, power_blocked
from cab import TSC_SELECTORS, selector_available
from profiles import CATALOG, UNKNOWN, BY_NAME
from demo import Demo
from tscx import normalize

class Desk:
    def __init__(self,auto=False):
        self.sim=self.ctrl=self.demo=None
        self.door_scan=None
        self.practice_pis=None
        self.closing=[]
        self.alerts={}
        self.held={}
        self.pressed=set()
        self.page='menu'
        self.region='NL'
        self.pick=CATALOG[0]
        self.level=65
        self.quit=self.configure=False
        self.language_request=None
        self.d={}
        self.epoch=None
        self.generation=0
        self.last_launch=-100.
        self.last=time.monotonic()
        self.tip=''
        self.until=0
        self.shadow={}
        self.panel=Physical(self)
        if auto:self.auto()
        else:self.practice(self.pick)

    def notify(self,i,msg):
        if msg:
            self.tip=msg
            self.until=time.monotonic()+1.6
            if 0<=i<32:self.alerts[i]=(msg,self.until)

    def drop_inputs(self):
        for i in list(self.held):self.up(i)
        self.pressed.clear()
        self.alerts.clear()
        self.shadow.clear()
        self.panel.reset()
        self.generation+=1

    def stop_live(self):
        if self.door_scan:
            self.door_scan.close()
            self.door_scan=None
        if self.sim:
            ctrl,sim=self.ctrl,self.sim
            self.sim=self.ctrl=None
            ctrl.stopping=True
            def shutdown():
                ctrl.close()
                sim.close()
            thread=threading.Thread(target=shutdown,daemon=True)
            thread.start()
            self.closing=[t for t in self.closing if t.is_alive()]+[thread]

    def close(self):
        self.drop_inputs()
        self.stop_live()
        for thread in self.closing:thread.join(5)

    def practice(self,p):
        self.drop_inputs()
        self.stop_live()
        self.pick=p
        self.region=p['region']
        self.demo=Demo(p)
        self.p=p
        self.d=self.demo.snapshot
        self.practice_pis=None
        if p['short']=='SNG 3':
            from pis_demo import PracticePIS
            self.practice_pis=PracticePIS()
            self.d.update(self.practice_pis.snapshot())
        self.epoch=None
        self.last=time.monotonic()
        self.goto('menu')

    def auto(self):
        if self.sim:
            self.goto('menu')
            return
        from simulator import Sim
        from controller import Control
        self.drop_inputs()
        self.demo=None
        self.practice_pis=None
        self.p=UNKNOWN
        self.d={}
        self.epoch=None
        self.sim=Sim()
        self.ctrl=Control(self.sim,self.notify)
        self.sim.start()
        self.goto('menu')

    def goto(self,page):
        if self.door_scan and page!='deuren':self.door_scan.cancel()
        self.page=page
        self.alerts.clear()
        if self.sim:
            self.sim.detail_page=page in ('meters','techniek','cabine','licht','opstart','safety','sng','deuren') or page.startswith('pis')
            if self.sim.detail_page:self.sim.changed(True)

    def keys(self):
        if self.page=='fleet':return fleet(self.region,self.pick)
        data=self.d
        if self.page=='deuren' and self.door_scan:
            data=dict(data,_door_scan=self.door_scan.state())
        return build(self.page,self.p,data,self.sim.status if self.sim else 'Demo',self.level)

    def connection_hint(self):
        """Explain the next step without inspecting processes on each redraw."""
        state=self.sim.status if self.sim else ''
        if state=='Kies rit':
            return 'TSW is verbonden. Kies een dienst en ga op de machinistenstoel zitten.'
        if state in ('Koppelen','Vertraagd'):
            return 'Wacht op de cabinegegevens. RailDeck probeert automatisch opnieuw te verbinden.'
        return 'Gebruik Start TSW. Draait TSW al zonder verbinding? Herstart het spel met -HTTPAPI.'

    def execute(self,i,a):
        if not a:return
        if a[0]=='key' and a[1] in ('[',']') and not has_loco(self.d):return
        if i<80 and len(a)>1 and a[1] in ('Throttle','TrainBrake','CombinedHandle','LocoBrake','ArrowHandle','A','D',"'",';','[',']'):
            # A stationary lever should pick up the new position before taking over.
            affected={'Throttle':('power',),'TrainBrake':('brake',),'LocoBrake':('loco',)}
            self.panel.idle_after_brake=False
            if a[1] in affected or a[1] in ('CombinedHandle','ArrowHandle'):
                self.panel.sent.pop(a[1],None)
            else:self.panel.sent.clear()
            for role in affected.get(a[1],('power','brake','loco')):
                self.panel.armed.discard(role)
                self.panel.target.pop(role,None)
        if a[0]=='emergency':
            for e in self.held.values():e[2]=float('inf')
            self.panel.disarm()
        if self.demo and a[0]=='pis':
            if not self.practice_pis:return
            msg=self.practice_pis.press(a[1])
            self.d.update(self.practice_pis.snapshot())
            if self.d['pis_edit']:
                if a[1]=='edit':self.goto('pis_letters')
            else:self.goto('pis')
            # A letter or station may now occupy the same key as the
            # previous action. Keep the new key readable and use the tip.
            self.notify(-1,msg)
        elif self.demo:
            self.notify(i,self.demo.press(i,a))
        elif self.ctrl and self.epoch and self.sim.snapshot.get('_id')==self.epoch:
            self.ctrl.queue(i,a,self.epoch)
        else:self.notify(i,'Geen rit')

    def down(self,i,a=None,repeat=True):
        if i in self.held:return
        if a is None:a=self.keys()[i].action
        if not a:return
        now=time.monotonic()
        self.held[i]=[a,now,now+.52 if repeat else float('inf')]
        op=a[0]
        if op=='page':self.goto(a[1])
        elif op=='door_scan':
            if (self.page!='deuren' or self.demo or not self.sim or not self.epoch
                    or self.sim.identity!=self.epoch):return
            if not self.door_scan:
                from door_scan import DoorScan
                self.door_scan=DoorScan(self.sim)
            self.door_scan.start()
        elif op=='language':self.language_request=a[1]
        elif op=='region':self.region=a[1]
        elif op=='fleet':self.goto('fleet')
        elif op=='pick':self.practice(BY_NAME[a[1]])
        elif op=='auto':self.auto()
        elif op=='bright':self.level=max(10,min(100,self.level+a[1]))
        elif op=='config':self.configure=True
        elif op=='launch':
            if not self.sim:return
            if now-self.last_launch<20:self.notify(i,'Laden')
            else:
                from windows_io import launch
                try:
                    self.last_launch=now
                    self.notify(i,'Laden' if launch() else
                                'Actief' if self.sim.online else 'Geen API')
                except OSError:self.notify(i,'Geen Steam')
        elif op=='setup' and not self.demo:pass
        elif op!='exit':self.execute(i,a)

    def up(self,i):
        item=self.held.pop(i,None)
        if self.demo:self.demo.release(i)
        elif item and item[0][0] in ('hold','press') and self.ctrl:self.ctrl.queue(i,('up',),self.epoch)

    def switch(self,role,down):
        if role not in TSC_MAP:return
        i=64+list(TSC_MAP).index(role)
        if down:
            if role in self.pressed:return
            page,k=TSC_MAP[role]
            key=build(page,self.p,self.d)[k]
            if role in ('doors_l','doors_r') and self.p['freight']:return
            # The 8F puts its cut-off wheel in the normal wiper slot. A
            # physical wiper press must never operate a replacement control.
            if role=='wiper' and key.action[:2] not in (('step','Wipers'),('key','V')):
                self.notify(-1,'Niet beschikbaar')
                return
            if role in TSC_SELECTORS:
                # Never turn an absolute selector into a relative W/S keypress.
                if not selector_available(role,key.action):
                    self.notify(-1,'Niet beschikbaar')
                    return
                speed=self.d.get('speed')
                if type(speed) not in (int,float) or not abs(speed)<.04:
                    self.notify(-1,'Sta stil')
                    return
            if not key.action:
                self.notify(-1,'Niet beschikbaar')
                return
            self.pressed.add(role)
            self.down(i,key.action,False)
        else:
            self.pressed.discard(role)
            self.up(i)

    def axis(self,role,value):
        if role not in ('power','brake','loco'):return
        action=axis_action(self.p,self.d,role,value)
        if action:self.execute(80+('power','brake','loco').index(role),action)

    def tick(self,now,repeat=True):
        if self.demo:
            self.demo.tick(min(.25,max(0,now-self.last)))
        elif self.sim:
            data=self.sim.snapshot if self.sim.valid() else {}
            if self.door_scan and self.page=='deuren' and (
                    data.get('DoorInterlock')!=self.d.get('DoorInterlock')
                    or type(data.get('speed')) not in (int,float) or not abs(data['speed'])<.04):
                self.door_scan.cancel()
            if self.epoch!=data.get('_id'):
                self.drop_inputs()
                self.epoch=data.get('_id')
                self.p=data.get('_profile',UNKNOWN)
                if self.p is not UNKNOWN:
                    self.pick=self.p
                    self.region=self.p['region']
                if self.page!='fleet':self.goto('menu')
            self.d=data
        self.last=now
        if repeat:self.repeat_keys(now)

    def repeat_keys(self,now):
        for i,held in list(self.held.items()):
            a,start,nxt=held
            if a[0]=='exit' and now-start>2:self.quit=True
            if now<nxt:continue
            if a[0]=='setup' and not self.demo and now-start>1:
                held[2]=float('inf')
                self.execute(i,a)
            elif ((a[0]=='step' and not a[-1]) or
                  (a[0]=='key' and a[1] in ('A','D',"'",';','[',']','.',','))):
                if not self.ctrl or self.ctrl.pending.unfinished_tasks==0:
                    held[2]=now+.21
                    self.execute(i,a)

class Physical:
    """Independent attachment. Inactive levers never overwrite a deck command."""
    def __init__(self,desk):
        self.desk=desk
        self.reset()

    def reset(self):
        self.device=''
        self.buttons=set()
        self.disarm()

    def disarm(self):
        self.levels={}
        self.armed=set()
        self.target={}
        self.sent={}
        self.command_epoch=None
        self.idle_after_brake=False
        self.wait_power_idle=False
        self.relative_position=0
        self.previous_linked=set()
        self.axis_sources={}

    def detach(self):
        if self.device:
            for role in self.buttons:self.desk.switch(role,False)
        self.reset()

    def sample(self,state,config,now,focused=True):
        desk=self.desk
        if not (state and config.get('enabled') and focused and desk.d):
            if self.device:self.detach()
            return
        name,axes,pressed=state
        first=name!=self.device
        if first:
            self.detach()
            self.device=name
        mapping=config.get('buttons',{})
        buttons={mapping[str(b)] for b in pressed if str(b) in mapping}
        if not first:
            for b in self.buttons-buttons:desk.switch(b,False)
            changed=buttons-self.buttons
            if len(buttons & TSC_SELECTORS.keys())>1 or 'emergency' in buttons:
                # Do not let set iteration order choose a direction. A blocked
                # selector must be released before a fresh press can take effect.
                changed.difference_update(TSC_SELECTORS)
            for b in changed:desk.switch(b,True)
        self.buttons=buttons
        if self.command_epoch!=desk.epoch:
            self.disarm()
            self.command_epoch=desk.epoch
        absolute=normalized(desk.p,desk.d)
        linked=ranges(desk.p,desk.d)
        # A USB lever can complete a whole movement between two dashboard
        # samples. Compare against the last request on the *shared* cab
        # handle until the game catches up or the request expires.
        available={node for node,steps in linked.values()}
        for node,(goal,stamp) in list(self.sent.items()):
            actual=desk.d.get(node)
            # A request timeout alone is no evidence that the game rejected
            # the command. Expire it only after another fresh handle sample.
            feedback=getattr(desk.sim,'slow_sample' if node=='ArrowHandle' else 'last',None)
            newer=isinstance(feedback,(int,float)) and feedback>stamp+.9
            if (node not in available or not isinstance(actual,(int,float))
                    or abs(actual-goal)<.0001 or (now-stamp>1.35 and newer)):
                self.sent.pop(node,None)
        loco_available=has_loco(desk.d)
        # The Arrow shares direction and power. Without a confirmed position
        # there is no safe way to infer its direction from a relative key.
        inhibit=power_blocked(desk.d) or (desk.p.get('short')=='Arrow III' and 'power' not in linked)
        if inhibit:
            self.idle_after_brake=False
            for name in ('Throttle','ArrowHandle','CombinedHandle'):self.sent.pop(name,None)
            self.target.pop('power',None)
            self.levels.pop('power',None)
            self.armed.discard('power')
            desk.shadow.pop('power',None)
        if not loco_available:
            self.sent.pop('LocoBrake',None)
            # Discard unexecuted steps, including steps still waiting for the
            # worker. Start with a new baseline when the brake returns.
            self.target.pop('loco',None)
            self.levels.pop('loco',None)
            self.armed.discard('loco')
            desk.shadow.pop('loco',None)
        relative_combined=desk.p.get('combined') and 'power' not in linked and 'brake' not in linked
        if not relative_combined or not ('power' in self.armed or 'brake' in self.armed):
            self.relative_position=0
        for role in self.previous_linked.symmetric_difference(linked):
            self.target.pop(role,None)
            self.armed.discard(role)
            if relative_combined and role in ('power','brake'):
                self.levels.pop(role,None)
        effective=desk.d
        if self.sent:
            effective={**desk.d,**{name:goal for name,(goal,_) in self.sent.items()}}
        # A partial report or a calibration change breaks the continuous
        # lever movement. Require a fresh pickup before sending anything.
        sources={role:tuple(spec) for role,spec in config.get('axes',{}).items() if spec[0] in axes}
        for role,source in self.axis_sources.items():
            if sources.get(role)!=source:
                self.target.pop(role,None)
                self.levels.pop(role,None)
                self.armed.discard(role)
                desk.shadow.pop(role,None)
                if role=='brake':self.idle_after_brake=False
        self.axis_sources=sources
        for role,(key,low,high) in config.get('axes',{}).items():
            if key not in axes or role not in ('power','brake','loco'):continue
            if role=='loco' and not loco_available:continue
            if role=='power' and inhibit:continue
            value=normalize(axes[key],low,high)
            old=self.levels.get(role)
            if old is not None and abs(value-old)<.014 and value not in (0.,1.):continue
            if value==old:continue
            self.levels[role]=value
            if old is None:continue
            if role not in self.armed:
                # Match the in-game position first. Relative control starts
                # with a baseline only and never sends an absolute jump.
                ref=absolute.get(role,value)
                if abs(ref-value)>.075 and (ref-old)*(ref-value)>0:continue
                self.armed.add(role)
            if role in linked:
                cmd=axis_action(desk.p,effective,role,value)
                if role=='brake' and linked[role][0]=='CombinedHandle':
                    # The brake can be applied and let go before a busy
                    # worker accepts either sample. Cancel outstanding
                    # power even though the brake never reached the sim.
                    coast=linked[role][1][0]
                    if cmd:self.idle_after_brake=False
                    elif ('brake' in self.target and effective.get('CombinedHandle',coast)>coast
                          and round(value*(len(linked[role][1])-1))==0):
                        self.idle_after_brake=True
                if cmd:self.target[role]=(value,now)
                else:self.target.pop(role,None)
            else:
                steps=round(value*8)-round(old*8)
                if not steps:continue
                prev=self.target.get(role,(0,0))[0]
                steps=max(-8,min(8,prev+steps)) if role not in self.previous_linked else steps
                if relative_combined and role in ('power','brake'):
                    # A/D cross idle. A return stroke can only undo steps
                    # requested on this side since pickup, never add power.
                    requested=self.relative_position if role=='power' else -self.relative_position
                    steps=max(steps,-max(0,requested))
                if steps:self.target[role]=(steps,now)
                else:self.target.pop(role,None)
                desk.shadow[role]=value
        # Both levers may write the same handle. Resolve their priority after
        # sampling both axes, even if the worker or dashboard is still behind.
        practice_combined=desk.d.get('demo') and desk.p.get('combined')
        if practice_combined or relative_combined or 'CombinedHandle' in desk.d.get('_handles',{}):
            notches=len(linked['brake'][1])-1 if 'brake' in linked else 8
            braking=round(self.levels.get('brake',0)*notches)>0
            if practice_combined and 'brake' not in self.target:
                # The XL or the on-screen lever can apply the brake too.
                braking=braking or desk.d['TrainBrake']>0
            if braking or self.wait_power_idle:
                self.target.pop('power',None)
                self.armed.discard('power')
                desk.shadow.pop('power',None)
                # Releasing the brake is not a request for traction.
                self.wait_power_idle=braking or self.levels.get('power',0)>0
        self.previous_linked=set(linked)
        if desk.ctrl and desk.ctrl.pending.unfinished_tasks:return
        if self.idle_after_brake:
            self.idle_after_brake=False
            route=linked.get('power')
            if route and route[0]=='CombinedHandle' and effective.get('CombinedHandle',route[1][0])>route[1][0]:
                cmd=axis_action(desk.p,effective,'power',0)
                if cmd:
                    if desk.ctrl and desk.epoch:self.sent[cmd[1]]=(cmd[2],now)
                    desk.execute(80,cmd)
                    return
        for role in ('brake','loco','power'):
            if role not in self.target:continue
            v,stamp=self.target.pop(role)
            if role in linked:
                cmd=axis_action(desk.p,effective,role,v)
                if not cmd:continue
                current=effective.get(cmd[1])
                if now-stamp>.55:
                    # Preserve a held idle or brake application during a slow
                    # write. Never replay traction or a brake reduction. Check
                    # both the cab and the last request awaiting feedback.
                    if role not in self.armed or self.levels.get(role)!=v:continue
                    name,steps=linked[role]
                    if role=='power':
                        if cmd!=('set',name,steps[0]):continue
                    else:
                        sign=1 if steps[-1]>steps[0] else -1
                        if cmd[2]==steps[0] or not all(
                                type(x) in (float,int) and (cmd[2]-x)*sign>0
                                for x in (current,desk.d.get(name))):continue
                if isinstance(current,(float,int)) and abs(current-cmd[2])<.0001:continue
                if desk.ctrl and desk.epoch:
                    self.sent[cmd[1]]=(cmd[2],now)
                desk.execute(80+('power','brake','loco').index(role),cmd)
            else:
                if now-stamp>1.25:continue
                delta=1 if v>0 else -1
                if relative_combined and role in ('power','brake'):
                    if not desk.ctrl or not desk.epoch or desk.sim.snapshot.get('_id')!=desk.epoch:continue
                    self.relative_position+=delta if role=='power' else -delta
                desk.execute(85,('key',relative(desk.p,role,delta)))
                if v!=delta:self.target[role]=(v-delta,stamp)
            if desk.ctrl:break
