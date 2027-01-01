"""Shared actions and 8×4 layout for keyboard, calibrated API and practice cabs."""
from dataclasses import replace
from math import isfinite
from layout import Key,nav,kb,hold,layout,PAGE_TITLES
from profiles import CATALOG,GROUPS,UNKNOWN
from i18n import LANGUAGES, get_language
from simulator import POWER,BRAKE,closest,SNG
import lamps,handles,pis,protection
import german_cabs
import rotem_practice
import steam_cab
import doors

EMPTY=Key('')
TONES={'NL':'yellow','DE':'cyan','AT':'red','GB':'purple','US':'green'}
PAGES={**PAGE_TITLES,**pis.PAGES,'menu':'Hoofdmenu','fleet':'Trein kiezen','safety':'Beveiliging','sng':'SNG extra','lang':'Taal kiezen','deuren':'Deuren'}
LOCO=tuple(i/8 for i in range(9))
SERVICE=tuple(i/8 for i in range(8))
TSC_SELECTORS={'forward':('rijden',16),'centre':('rijden',17),
               'reverse':('rijden',18),'master':('opstart',8)}
TSC_MAP={'ack':('safety',10),'release':('safety',11),'override':('safety',12),
         'horn':('rijden',14),'sand':('safety',15),'doors_l':('rijden',8),'doors_r':('rijden',9),
         'lights':('rijden',10),'wiper':('rijden',13),'safety':('safety',8),'emergency':('rijden',31),
         **TSC_SELECTORS}


def selector_available(role,action):
    """Only direct cab actions. A shared slot can also be a page or a steam valve."""
    if role=='master':
        return (action[:2] in (('step','MasterKey'),('step','TubeKey'),('step','ArrowPlug'))
                or action[:2]==('set','Reverser'))
    return action[:2] in (('set','Reverser'),('set','TubeDirection'),('arrow','ArrowHandle'))

def sng_parking(d):
    """Return the confirmed state, a transition, or unknown feedback."""
    if d.get('demo') and 'hand' in d:
        return 'Vast' if d['hand']>.01 else 'Los'
    if d.get('class')=='RVM_SEH_EWS_Class66_C':
        # This vehicle reports the actual parking brake movement on Handbrake.
        amount=d.get('hand')
        if type(amount) not in (int,float) or not 0<=amount<=1:return ''
        if amount==0:return 'Los'
        if amount==1:return 'Vast'
        return '…'
    valve,force=d.get('parkValve'),d.get('parkForce')
    if (type(valve) not in (int,float) or valve not in (1,2)
            or type(force) not in (int,float) or not isfinite(force) or force<0):
        return ''
    if valve==1 and force>0:return 'Vast'
    if valve==2 and force==0:return 'Los'
    return '…'

def electric_brake(d):
    """Translate a known handle detent to a percentage, separate from pressure."""
    shared=handles.shared_brake(d)
    if shared:
        return handles.shared_label(shared,handles.brake_index(shared,d.get('Throttle'),d.get('PowerNotch')))
    steps=d.get('_special',{}).get('DynamicBrake',())
    value=d.get('DynamicBrake')
    if (len(steps)<2 or type(value) not in (int,float) or not isfinite(value)
            or not any(abs(value-v)<.015 for v in steps)):
        return 'Geen stand'
    level=closest(value,steps)
    if not level:return 'Los'
    return f'{(steps[level]-steps[0])/(steps[-1]-steps[0]):.0%}'

def fleet(region,selection):
    out=[EMPTY]*32
    out[0]=nav('Menu','menu','menu','yellow')
    for i,area in enumerate(GROUPS,1):
        out[i]=Key(GROUPS[area],'map',TONES[area],('region',area),area,area==region)
    out[6]=Key('Auto','link','green',('auto',),'TSW 7')
    out[7]=Key('TSC-X','levers','purple',('config',),'Instellen')
    for i,p in enumerate((p for p in CATALOG if p['region']==region),8):
        out[i]=Key(p['short'],'fleet:'+p['name'],TONES[region],('pick',p['name']),p['tag'],p is selection)
    out[31]=Key('Demo','play','yellow',('pick',selection['name']),'Herstart')
    return out

def ranges(p,d):
    """Steps in order from zero to max. Combined controls share their coast."""
    if d.get('demo') or p['icm']:
        return {'power':('Throttle',POWER),'brake':('TrainBrake',BRAKE[2:-1] if p['icm'] else SERVICE),
                **({'loco':('LocoBrake',LOCO)} if d.get('demo') else {})}
    h=d.get('_handles',{})
    if 'CombinedHandle' in h:
        steps=h['CombinedHandle']
        neutral=steps.index(handles.neutral(d['class']))
        return {'power':('CombinedHandle',steps[neutral:]),
                'brake':('CombinedHandle',steps[:neutral+1][::-1])}
    result={role:(k,h[k]) for role,k in [('power','Throttle'),('brake','TrainBrake'),
                                          ('loco','LocoBrake')] if k in h}
    if p['short']=='Arrow III' and 'ArrowHandle' in d.get('_special',{}):
        state=d.get('ArrowHandle',0)
        if abs(state)>.15 and d.get('ArrowPlug'):
            sign=1 if state>0 else -1
            result['power']=('ArrowHandle',tuple(sign*i/5 for i in range(1,6)))
    return result

def has_loco(d):
    """Require a separately identified brake with feedback before sending [ or ]."""
    value=d.get('LocoBrake')
    return bool(d.get('demo') or (d.get('_nodes',{}).get('LocoBrake')
                and type(value) in (float,int) and isfinite(value)))

def power_blocked(d):
    if d.get('demo'):return False
    if german_cabs.invalid_selector(d):return True
    if (d.get('_profile',{}).get('short') in ('SD40-2','SD40 TTC') and 'MasterKey' in d.get('_special',{})
            and d.get('MasterKey')==0 and d.get('Throttle')==0):return True
    if 'ArrowHandle' in d.get('_special',{}):
        return not d.get('ArrowPlug') or abs(d.get('ArrowHandle',0))<.15
    gate=handles.guarded_power(d.get('class'))
    return bool(gate and ('Throttle' not in d.get('_handles',{}) or
                         not handles.in_power_range(gate,d.get('Throttle'))))

def axis_scale(p,name,steps):
    if name=='Throttle':
        return handles.traction_scale(p['short'],steps)
    return ()

def lever_detail(p,name,steps,position):
    train=p['short']
    if name=='CombinedHandle' and train in ('802 ×5','802 ×9','323 TTC','XC 220'):
        # Use the cab's own power/brake notches where they are numbered.
        if steps==(0.,.25,.5,.75,1.):
            return f'P{position}' if position else 'Uit'
        if steps==(0.,-.2,-.4,-.6):
            return f'B{position}' if position else 'Los'
        if train in ('802 ×5','802 ×9') and steps[-1]==-.9:
            if position==0:return 'Los'
            if position==1:return 'Min'
            return f'{.25+(-steps[position]-.25)*.75/.65:.0%}'
    if train in ('TfW 150/2','GWR 150/2','153 PRM','153 Lite'):
        if name=='Throttle' and len(steps)==8:
            return f'P{position}' if position else 'Uit'
        if name=='TrainBrake' and steps==(0.,.25,.5,.75):
            return f'B{position}' if position else 'Los'
    scale=axis_scale(p,name,steps)
    if scale:
        if position==0:return 'Uit'
        if position==1:return 'Min'
        return f'{scale[position]:.0%}'
    return f'{position/(len(steps)-1):.0%}'

def normalized(p,d):
    result={}
    for role,(name,steps) in ranges(p,d).items():
        if role=='power' and power_blocked(d):continue
        if isinstance(d.get(name),(float,int)):
            pos=closest(d[name],steps)
            scale=axis_scale(p,name,steps)
            result[role]=scale[pos] if scale else pos/(len(steps)-1)
    return result

def axis_action(p,d,role,amount):
    if handles.tube_parked(p,d):return ()
    if role=='power' and power_blocked(d):return ()
    route=ranges(p,d).get(role)
    if not route:return ()
    name,steps=route
    if handles.needs_brake_reset(p,d,name):return ()
    if (name=='TrainBrake' and (p['short'] in handles.VALVE_STOPS or p['short'] in handles.LAP_BRAKES)
            and d.get(name,0)>steps[-1]+.02 and not d.get('demo')):return ()
    scale=axis_scale(p,name,steps)
    pos=closest(amount,scale) if scale else round(max(0,min(1,amount))*(len(steps)-1))
    if name=='CombinedHandle':
        # Returning an unused lever to zero must never release the other one.
        other='brake' if role=='power' else 'power'
        if normalized(p,d).get(other,0)>0 and (pos==0 or role=='power'):return ()
    return ('set',name,steps[pos])

def relative(p,role,delta):
    return {'power':('D','A'),'brake':(('A','D') if p['combined'] else (';',"'")),
            'loco':('[',']')}[role][int(delta>0)]

def emergency_key(p,d):
    if (p['short'] in ('DB 766','766 TTC','BR 143','BR 111') and not d.get('demo')
            and d.get('_special',{}).get('EmergencyValve')==(0,1)
            and d.get('EmergencyValve') in (0,1)):
        applied=d['EmergencyValve']==1
        return Key('Noodrem','emergency','red',('emergency','EmergencyValve'),
                   'Vast' if applied else 'Kraan',applied)
    return Key('Noodrem','emergency','red',('emergency',),'',bool(d.get('demo') and d.get('TrainBrake')==1))

def drive(p,d):
    routes=ranges(p,d)
    def lever(role,i):
        if handles.tube_parked(p,d):
            if d.get('demo') and d.get('TubeBrake')==-.7777 and role=='brake' and not i:
                return Key('Rem los','brake','orange',('set','TrainBrake',0),'Noodrem')
            return nav('Opstart','key','opstart','orange') if i==0 else EMPTY
        power=role=='power'
        color='green' if power else 'orange'
        icon=('minus','plus','power') if power else ('brake-','brake+','brake')
        label=('Tractie','Tractie','Nul') if power else ('Rem losser','Rem meer','Rem los')
        n={-1:0,1:1,0:2}[i]
        if (not power and p['short']=='66 TTC' and 'BrakeRocker' in d.get('_special',{})
                and 'BrakeRocker' in d and not d.get('demo')):
            value=d['BrakeRocker']
            if type(value) not in (int,float) or not isfinite(value) or not -1<=value<=1:
                return Key('Rem',icon[n],'gray',(),'Geen stand')
            if i==0:
                return Key('Hold','brake','orange',('set','BrakeRocker',0),'Rem',abs(value)<.02)
            return Key(label[n],icon[n],'orange',('hold','BrakeRocker',i,0),'Rem',abs(value-i)<.02)
        if power and power_blocked(d):
            if p['short']=='BR 143':
                return Key('Snelheid',icon[n],'gray',(),'Geen stand')
            if p['short'] in ('SD40-2','SD40 TTC'):
                return Key(label[n],icon[n],'gray',(),'Sleutel')
            if p['short']=='Arrow III':
                return Key(label[n],icon[n],'gray',(),'Richting' if d.get('ArrowPlug') else 'Sleutel')
            return Key(label[n],icon[n],'gray',(),'Dyn. rem' if 'Throttle' in d else 'Geen stand')
        if role not in routes:
            if not i:return Key('Combi' if p['combined'] else ('Tractie' if power else 'Rem'),'levers','gray',(),'Via toets')
            return kb(label[n],icon[n],relative(p,role,i),color,'Combi' if p['combined'] else 'Toets')
        name,steps=routes[role]
        if handles.needs_brake_reset(p,d,name):
            cmd=('brake_reset',name,steps[-1]) if not power and i<0 else ()
            return Key(label[n],icon[n],'orange' if cmd else 'gray',cmd,'Noodrem')
        scale=normalized(p,d).get(role,0.)
        cmd=('step',name,steps,i,False) if i else ('set',name,steps[0])
        if name=='TrainBrake' and handles.valve_not_released(p,d):
            return Key(label[n],icon[n],color,cmd,'Geblokkeerd')
        if name=='TrainBrake' and p['short'] in handles.LAP_BRAKES and not d.get('demo'):
            value=d.get(name,0.)
            if value>.62:
                return Key(label[n],icon[n],color,('set',name,.6) if i<0 else (),
                           'Noodrem' if value>.9 else 'Handle off')
            position=closest(value,steps)
            return Key(label[n],icon[n],color,cmd,('Los','Vast','Lap','Dienstrem')[position],not i and position==0)
        if name=='TrainBrake' and not d.get('demo') and p['short'] in handles.VALVE_STOPS and d.get(name,0)>steps[-1]+.02:
            sup,off=handles.VALVE_STOPS[p['short']]
            detail='Handle off' if d[name]>(sup+off)/2 else 'Suppression'
            if d[name]>.94:detail='Noodrem'
            return Key(label[n],icon[n],color,('set',name,steps[-1]) if i<0 else (),detail)
        if name=='CombinedHandle' and scale==0:
            other='brake' if power else 'power'
            if normalized(p,d).get(other,0)>0:
                if i<=0 or power:cmd=()
        detail=f'{scale:.0%}'
        if not d.get('demo') and isinstance(d.get(name),(float,int)):
            detail=lever_detail(p,name,steps,closest(d[name],steps))
        return Key(label[n],icon[n],color,cmd,detail,not i and scale==0)
    alerter=d.get('alerter') or {}
    warning=d.get('warning') or alerter.get('AleterState') or alerter.get('AlerterState')
    confirm=kb('Bevestig','check','Q','yellow',active=bool(warning))
    if 'AlertAck' in d.get('_special',{}) and 'AlertAck' in d:
        confirm=Key('Bevestig','check','yellow',('hold','AlertAck',*d['_special']['AlertAck']),'',bool(warning))
    power_keys=german_cabs.power_keys(d) or [lever('power',i) for i in (-1,1,0)]
    return power_keys+[lever('brake',i) for i in (-1,1,0)]+[confirm,emergency_key(p,d)]

def security(p,d):
    s=p['safety']
    demo=d.get('demo')
    enabled=d.get('safety') if demo else d.get('atbrun')
    status='Ingreep' if d.get('atbstop') else ('Aan' if enabled else 'Uit' if enabled is False else 'Wissel')
    switch=Key(s,'warning','orange',('safety','toggle') if demo else ('key','CTRL+ENTER'),status,bool(enabled))
    dead=kb('Dodeman','check','SHIFT+ENTER','orange','Wissel',bool(d.get('DeadManFuse')))
    free=Key('Vrijgeven','unlock','orange',('safety','release') if demo else ('key','END'))
    ack=kb('Bevestig','check','Q','yellow')
    override=EMPTY
    if s in ('PZB','AWS'):
        ack=kb('Wachsam' if s=='PZB' else 'AWS reset','check','PAGEDOWN' if s=='PZB' else 'Q','yellow')
        override=kb('Befehl' if s=='PZB' else 'TPWS','warning','DELETE','orange')
    elif s=='ATB':
        if p['icm']:
            base=layout('rijden',d)
            switch,free=base[20:22]
            dead=layout('opstart',d)[18]
            # ATB has a separate acknowledgement button. An override request
            # must never operate the isolation switch on the coupling page.
            ack=hold('ATB kwit','check','ATBAcknowledge',tone='yellow')
        elif not demo:
            free=EMPTY
            if 'ATBFuse' in d.get('_special',{}) and 'ATBFuse' in d:
                state='Actief' if enabled else 'Sleutel' if not d.get('atbcab') else 'Stand-by' if d['ATBFuse'] else 'Uit'
                switch=Key('ATB aan','check' if enabled else 'warning','green' if enabled else 'orange',
                           ('enable_atb',),state,bool(enabled))
    elif not demo:free=EMPTY
    roles=d.get('_special',{})
    def guarded(k,title,icon,original):
        if k not in roles or k not in d:return original
        positions=roles[k]
        on=abs(d[k]-positions[1])<.1
        return Key(title,icon,'green' if on else 'orange',('step',k,positions,1,True),
                   'Aan' if on else 'Uit',on)
    def momentary(k,title,icon,original):
        if k not in roles or k not in d:return original
        down,rest=roles[k]
        return hold(title,icon,k,down,rest,'yellow')
    if s=='PZB':
        switch=guarded('PZBSwitch','PZB','warning',switch)
        dead=guarded('SifaSwitch','Sifa','check',dead)
        ack=momentary('PZBAck','Wachsam','check',ack)
        free=momentary('PZBRelease','Vrijgeven','unlock',free)
        override=momentary('PZBOverride','Befehl','warning',override)
    elif s=='AWS':
        switch=guarded('AWSSwitch','AWS','warning',switch)
        ack=momentary('AWSAck','AWS reset','check',ack)
        dead=guarded('DSDSwitch','DSD','check',dead)
    elif s=='ATB' and not p['icm']:
        dead=guarded('DeadManFuse','Dodeman','check',dead)
    elif p['region']=='US':
        ack=momentary('AlertAck','Bevestig','check',ack)
    if s=='Geen':switch=dead=EMPTY
    bell=momentary('Buzzer','Zoemer','bell',kb('Bel','bell','B'))
    has_bell=protection.bell(p['short'],'F') if demo else roles.get('Bell')==(0,1)
    bell_value=d.get('Bell') if demo else d.get('BellState')
    if has_bell and bell_value in (0,1):
        ringing=bool(bell_value)
        bell=Key('Bel','bell','yellow',('set','Bell',int(not ringing)),
                 'Aan' if ringing else 'Uit',ringing)
    reminder=kb('DRA','reset','PAGEDOWN') if s=='AWS' else EMPTY
    if s=='AWS' and roles.get('DRASwitch')==(0,1) and d.get('DRASwitch') in (0,1):
        on=d['DRASwitch']==1
        reminder=Key('DRA','reset','red' if on else 'gray',('set','DRASwitch',int(not on)),
                     'Aan' if on else 'Uit',on)
    signaller=(hold('Seinpost','link','ContactSignaller') if p['icm']
               else kb('Seinpost','link','TAB',detail='Menu'))
    if p['short']=='8F TTC':
        free=override=EMPTY  # Keep the TSC-X release and override slots unassigned.
        value=protection.steam_sand_position(d)
        # Cab and coupling reuse the front sand key from the safety page.
        contacts=[EMPTY]*3 if value is None else [
            Key('Zand voor','up','yellow',('hold','SteamSand',1,0),'Vasthouden',value>.95),
            Key('Zand achter','down','yellow',('hold','SteamSand',-1,0),'Vasthouden',value<-.95),
            Key('Zand uit','minus','cyan',('set','SteamSand',0),'',abs(value)<.05)]
    else:
        sand='Wielslip' if p['short'] in doors.INTERCITY else 'Zand'
        contacts=[momentary('Sander',sand,'down',kb(sand,'down','X')),reminder,
                  momentary('AlertAck','Sifa kwit' if s=='PZB' else 'Alert','check',kb('Alert','check','Q','yellow'))]
    return [switch,dead,ack,free,override,signaller,bell,*contacts,
            nav('Opstart','key','opstart'),nav('Rijden','train','rijden'),nav('Meters','gauge','meters'),
            nav('Licht','light','licht'),nav('Cabine','seat','cabine'),kb('Pauze','pause','ESC','gray')]

def extra_lights(p,d):
    if d.get('demo'):
        items=lamps.for_cab(p['aliases'][0],'F')
    else:
        items={k:(d['_nodes'][k],steps) for k,steps in d.get('_lamps',{}).items() if k in d}
    result=[]
    selection=None if d.get('demo') else lamps.passenger_mode(d.get('class'),d.get('CoachLights'))
    for title,(node,steps) in items.items():
        name=title
        if d.get('demo'):
            if title in ('Trein aan','Trein uit','Reizigers'):name='TrainLights'
            if title in ('Cabine','Meters'):name='CabLight' if title=='Cabine' else 'GaugeLights'
        value=d.get(name,0.)
        if len(steps)==1:
            cmd=('hold',name,steps[0],lamps.rest(node))
            desc='Druk'
            if d.get('demo'):
                on=0 if title.endswith(' uit') else steps[0]
                cmd=('set',name,on)
                if name=='TrainLights':desc='Aan' if value else 'Uit'
        else:
            cmd=('step',name,steps,1,True)
            desc=f'{value:.0%}' if len(steps)>2 else ('Aan' if value>.5 else 'Uit')
        active=len(steps)>1 and value>.5
        actor=p['aliases'][0] if d.get('demo') else d.get('class')
        specific=lamps.state(p['short'],actor,title,steps,value)
        if specific is not None:desc,active=specific
        if selection==title and len(steps)==1:
            desc=f"{d['CoachLights']['Intensity']:.0%}"
            active=True
        result.append(Key(title,'bulb','yellow',cmd,desc,active))
    return (result+[EMPTY]*8)[:8]

def tube_start(d):
    """Keep the operational EP range separate from the locked positions."""
    demo=d.get('demo')
    controls=d.get('_special',{})
    def switch(name,title,icon):
        if not demo and (name not in controls or name not in d):return EMPTY
        on=bool(d.get(name))
        return Key(title,icon,'yellow',('step',name,(0,1),1,True),'Aan' if on else 'Uit',on)
    keys=[switch('TubeKey','Stuursleutel','key'),switch('TubeControl','Stuurstroom','power'),
          switch('TubeDirKey','Rijsleutel','key'),switch('TubeDeadman','Dodeman','check')]
    for label,value in zip(('Achteruit','Inter','Vooruit','Auto','Uit'),handles.TUBE_SWITCHES['TubeDirection'][1]):
        available=demo or ('TubeDirection' in controls and 'TubeDirection' in d)
        keys.append(Key(label,'levers','green',('set','TubeDirection',value),'Richting',
                        abs(d.get('TubeDirection',99)-value)<.02) if available else EMPTY)
    for label,value in zip(('Afsluiten','Noodstand','Dienstrem','Lap','EP max'),handles.TUBE_BRAKES):
        available=demo or 'CombinedHandle' in d.get('_handles',{})
        active=abs(d.get('TubeBrake' if demo else 'CombinedHandle',99)-value)<.02
        keys.append(Key(label,'brake','orange',('tube_brake','CombinedHandle',value),
                        'Opstart' if value==-.7777 else 'Rem',active) if available else EMPTY)
    return keys+[Key('Rijklaar','play','yellow',('setup',),'Demo') if demo else nav('Meters','gauge','meters'),
                 nav('Rijden','train','rijden')]

def build(page,p,d,status='Offline',level=65):
    if page=='lang':
        keys=[EMPTY]*32
        keys[0]=nav('Menu','menu','menu','yellow')
        keys[1]=Key('Taal','map','cyan',(),get_language().upper())
        for i,(code,name) in enumerate(LANGUAGES.items(),8):
            current=code==get_language()
            keys[i]=Key(name,'check' if current else '','green' if current else 'blue',
                        ('language',code),code.upper(),current)
        keys[31]=emergency_key(p,d)
        return keys
    if page=='sng' and p['short']!='SNG 3':page='menu'
    if page=='deuren' and p['short'] not in doors.TRAINS:page='menu'
    if page in pis.PAGES:
        if p['short']=='SNG 3':return pis.page(page,d,drive(p,d)[-1])
        page='menu'
    demo=d.get('demo',False)
    connected=bool(d)
    common=page in ('menu','meters','deck','beeld','hud','rijden')
    base=page if page!='safety' and (common or p['icm']) else 'rijden'
    display_data=d
    if (german_cabs.invalid_selector(d) or
            'Throttle' in d and (type(d['Throttle']) not in (int,float) or not isfinite(d['Throttle']))):
        display_data={k:v for k,v in d.items() if k!='Throttle'}
    out=layout(base,display_data,status,connected,level)
    if base!=page:out[0]=nav('Menu','menu','menu','yellow',True,PAGES[page])
    sec=security(p,d)
    demo_key=Key('Treinen','train','yellow',('fleet',),'Demo',demo)
    auto=Key('Auto','link','green',('auto',),'TSW 7',not demo)
    cfg=Key('TSC-X','levers','purple',('config',),'Instellen')
    pause=kb('Pauze','pause','ESC','gray','Verder' if d.get('paused') else '')
    if page=='menu':
        out[0]=Key('Demo' if demo else 'Auto','menu','yellow',('fleet',) if demo else ('page','deck'),
                   p['short'] if connected else status,True)
        out[3]=nav(p['safety'],'warning','safety','red' if d.get('atbstop') else 'orange',
                   bool(d.get('atbrun') or d.get('safety')),'Ingreep' if d.get('atbstop') else 'Beveiliging')
        out[4:7]=[demo_key,auto,cfg]
        out[7]=Key('Opnieuw','reset','blue',('pick',p['name']),'Demo') if demo else (
            Key('Start TSW','play','green',('launch',),'Met API') if not connected else pause)
        if not demo and not connected and status=='Kies rit':
            out[7]=Key('Kies rit','seat','cyan',(),'TSW 7')
        out[12]=nav('Beveiliging','warning','safety','orange')
        out[13]=nav('Bestemming','map','pis','cyan') if p['short']=='SNG 3' else pause if demo else EMPTY
        if p['short'] in doors.TRAINS and (demo or 'DoorInterlock' in d):
            icon,tone,detail=doors.lock_status(d)
            out[13]=nav('Deuren',icon,'deuren',tone,tone=='orange',detail)
        out[19]=Key('Afstand','map','green',(),f"{d.get('km',0):.2f} km") if demo else EMPTY
        if p['short']=='SNG 3':out[19]=nav('SNG extra','levers','sng','purple')
        out[20]=Key('Treintype','train',TONES.get(p['region'],'blue'),(),p['short']) if connected else EMPTY
        out[21]=Key('Maximum','speed','cyan',(),str(p['vmax'])+' km/h') if demo else EMPTY
        if not demo and ('DynamicBrake' in d.get('_special',{}) or handles.shared_brake(d)):
            state=electric_brake(d)
            out[19]=nav('Dyn. rem','brake','techniek','green' if state=='Los' else 'orange',
                        state not in ('Los','Geen stand'),state)
        if not demo and 'ParkApply' in d.get('_special',{}):
            state=sng_parking(d)
            destination='sng' if p['short']=='SNG 3' else 'techniek'
            out[21]=nav('Parkeerrem','brake',destination,'green' if state=='Los' else 'orange',
                        state=='Vast',state or 'Controleer')
    elif page=='deck':
        out[8]=demo_key
        out[9]=auto
        out[12]=cfg
        out[14]=nav('Taal','map','lang','cyan',detail=get_language().upper())
        out[13]=Key('Opnieuw','reset','yellow',('pick',p['name']),'Demo') if demo else Key('Start TSW','play','green',('launch',))
        if demo:out[21]=nav('Terug','back','menu','yellow')
    elif page=='safety':
        out[8:24]=sec
        if emergency_key(p,d).action==('emergency','EmergencyValve'):
            applied=d['EmergencyValve']==1
            out[16]=Key('Herstel','reset','orange',('set','EmergencyValve',0) if applied else (),
                        'Noodrem',applied)
    if p['icm']:
        if page=='rijden':out[23]=pause
        return out
    out[24:]=drive(p,d)
    if page in ('menu','deck','safety','beeld','hud'):return out
    if page=='meters':
        if 'lock' not in d:out[14]=EMPTY
        out[15]=nav('Beveiliging','warning','safety','orange')
        out[19:22]=[sec[0],sec[2],sec[3]]
        return out
    def button(title,icon,key,name='',color='blue',action=None):
        value=d.get(name)
        state=bool(name and value is not None and value>.5)
        return Key(title,icon,color,action if demo and action else ('key',key),
                   ('Aan' if state else 'Uit') if demo and name and value is not None else '',state)
    def toggle(title,icon,key,name,color='yellow'):
        return button(title,icon,key,name,color,('step',name,(0,1),1,True))
    def duo(title,icon,inc,dec,name,color='blue'):
        keys=[button(title+' +',icon,inc,'',color,('set',name,1)),
              button(title+' –',icon,dec,'',color,('set',name,0))]
        # The game turns these only while its key is held down.
        return [replace(k,action=('press',k.action[1])) if name in ('hand','Engine') and k.action[0]=='key'
                else k for k in keys]
    def adj(title,name,up,down):
        if not demo and name=='DynamicBrake' and handles.guarded_power(d.get('class')):
            steps=handles.shared_brake(d)
            index=handles.brake_index(steps,d.get('Throttle'),d.get('PowerNotch'))
            if index is None:
                detail='Eerst nul' if steps and handles.in_power_range(handles.guarded_power(d['class']),d.get('Throttle')) else 'Geen stand'
                return [Key(title,icon,'gray',(),detail) for icon in ('minus','plus')]
            if p['short'] in handles.SETUP_NEEDS_DIRECTION and index==0 and d.get('Reverser')==0:
                return [Key(title,icon,'gray',('shared_brake','Throttle',delta),'Richting')
                        for icon,delta in [('minus',-1),('plus',1)]]
            return [Key(title,icon,'orange',('shared_brake','Throttle',delta),handles.shared_label(steps,index))
                    for icon,delta in [('minus',-1),('plus',1)]]
        if not demo and name=='DynamicBrake' and name in d.get('_special',{}):
            steps=d['_special'][name]
            detail=electric_brake(d)
            if detail=='Geen stand':
                return [Key(title,icon,'gray',(),'Geen stand') for icon in ('minus','plus')]
            return [Key(title,icon,'orange',('step',name,steps,delta,False),detail)
                    for icon,delta in [('minus',-1),('plus',1)]]
        if name=='LocoBrake' and not has_loco(d):return [EMPTY,EMPTY]
        if name=='LocoBrake' and name in d.get('_handles',{}):
            levels=d['_handles'][name]
            scale=closest(d[name],levels)/(len(levels)-1)
            return [Key(title,icon,'orange',('step',name,levels,delta,False),f'{scale:.0%}')
                    for icon,delta in [('minus',-1),('plus',1)]]
        return [button(title,icon,k,'','orange',('step',name,LOCO,n,False))
                for icon,k,n in [('minus',down,-1),('plus',up,1)]]
    lamps_row=extra_lights(p,d)
    coach=next((k for k in lamps_row if k.label in ('Reizigers','Treinlicht')),None)
    direct={k.label:k for k in lamps_row if k.action and not demo}
    cab=direct.get('Cabine') or toggle('Cabine','cab','L','CabLight')
    if demo and p['short']=='LU 1972':
        cab=next(k for k in lamps_row if k.label=='Cabine')
    head=kb('Front +','light','H','yellow')
    dim=kb('Front –','moon','SHIFT+H','yellow')
    # Use the same verified channel on the driving, lighting and TSC-X pages.
    # Preserve the keyboard shortcut for vehicles with no calibrated switch.
    def light_pair(title,icon,original,labels):
        source=next((direct[label] for label in labels if label in direct),None)
        if not source or source.action[0]!='step':return original
        return [Key(title+sign,icon,'yellow',(*source.action[:3],delta,True),source.detail,source.active)
                for sign,delta in ((' +',1),(' –',-1))]
    head,dim=light_pair('Front','light',(head,dim),('Sein voor','Seinen'))
    extra=d.get('_special',{})
    direction=extra.get('Reverser',()) if not demo and 'Reverser' in d else ()
    minimum=None
    voyager_demo=demo and p['short']=='XC 220'
    if voyager_demo or (p['short']=='XC 220' and 'CombinedHandle' in d
                         and handles.VOYAGER_MIN_BRAKE in d.get('_handles',{}).get('CombinedHandle',())):
        brake_value=-d['TrainBrake'] if demo else d['CombinedHandle']
        value=handles.VOYAGER_MIN_BRAKE
        minimum=Key('Min. rem','brake','orange',('voyager_min','CombinedHandle',value),
                    'Richting',abs(brake_value-value)<.01)
    steam=p['kind']=='steam'
    wiper=kb('Wissers +','wiper','V')
    slower=kb('Wissers –','wiper','SHIFT+V')
    horn=kb('Tyfoon','horn','SPACE','cyan')
    door_l=button('Links','doorL','Y','PassengerDoor_FL','green')
    door_r=button('Rechts','doorR','U','PassengerDoor_FR','green')
    door_pair=doors.pair(p['short'],d,page) if page!='cabine' else None
    if door_pair:
        def door_key(title,icon,role,opened):
            if not role:
                if page!='deuren' and not any(active for _,active in door_pair):
                    return nav('Deuren','unlock','deuren','orange',True,'Niet vast')
                return Key(title,icon,'gray',(),'Sluiten')
            release=role in doors.RELEASE
            return Key(title,icon,'green' if release else 'orange',('hold',role,1,0),
                       'Vrijgeven' if release else 'Sluiten',opened)
        door_l=door_key('Links','doorL',*door_pair[0])
        door_r=door_key('Rechts','doorR',*door_pair[1])
    if page=='deuren':
        doors.page(out,p,d,door_l,door_r)
        return out
    if p['short']=='ÖBB 4024' and not demo and 'DoorSide' in extra:
        value=d.get('DoorSide')
        def unlock(left):
            title,icon=('Links','doorL') if left else ('Rechts','doorR')
            position,locked=(.25,0) if left else (.75,1)
            if value not in (0,.25,.5,.75,1):
                return Key(title,icon,'gray',(),'Geen stand')
            selected=value in (position,.5)
            if not selected and value not in (0,1):
                return Key(title,icon,'gray',(),'Sluiten')
            goal=locked if selected else position
            return Key(title,icon,'green',('set','DoorSide',goal),
                       'Sluiten' if selected else 'Vrijgeven',selected)
        door_l,door_r=unlock(True),unlock(False)
    if p['short']=='SNG 3' and not demo:
        def door(side):
            values=[d.get('PassengerDoor_'+end+side) for end in 'FB']
            opened=any(v is not None and v>.15 for v in values)
            state='Open' if opened else 'Dicht' if None not in values else ''
            left=side=='L'
            return kb('Links' if left else 'Rechts','door'+side,'Y' if left else 'U','green',state,opened)
        door_l,door_r=door('L'),door('R')
    if p['freight']:door_l=door_r=EMPTY
    if 'Wipers' in extra and 'Wipers' in d:
        steps=extra['Wipers']
        labels=protection.wiper_labels(p['short'])
        index=closest(d['Wipers'],steps)
        wiper=Key('Wissers +','wiper','cyan',('step','Wipers',steps,1,True),
                  labels[index] if labels and index<len(labels) else 'Stand '+str(1+index))
        slower=Key('Wissers –','wiper','cyan',('step','Wipers',steps,-1,True),wiper.detail)
    if 'HornHigh' in extra and 'HornHigh' in d:
        horn=hold('Hoog' if 'HornLow' in extra else 'Tyfoon','horn','HornHigh',*extra['HornHigh'])
    if steam:cab=wiper=EMPTY
    if page=='rijden':
        forward=kb('Richting +','up','W','green')
        back=kb('Richting –','down','S','green')
        center=nav('Standen','levers','standen')
        if demo or direction:
            reverse,neutral,ahead=(0,.5,1) if demo else direction[:3]
            forward,center,back=[Key(label,icon,'green',('set','Reverser',v),'',not d.get('VoyagerOff') and abs(v-d.get('Reverser',-1))<.02)
                               for label,icon,v in [('Vooruit','up',ahead),('Neutraal','minus',neutral),('Achteruit','down',reverse)]]
        if direction and p['short'] in ('ICE 3M','ICE T','ÖBB 4024'):
            center=Key('Uit','power','gray',('set','Reverser',neutral),'Richting',abs(d['Reverser']-neutral)<.02)
        if direction and not demo and p['short'] in ('Rotem','Palm Cloud','GP38-2') and d.get('DirectionEnabled') is False:
            forward=Key('Vooruit','up','gray',forward.action,'Geblokkeerd',forward.active)
            back=Key('Achteruit','down','gray',back.action,'Geblokkeerd',back.active)
        if not demo and p['short']=='BR 294' and isinstance(d.get('Direction294'),dict):
            # Inactive controls can report reverse while no stand is selected.
            # The proxy can show .5 with reverse already engaged.
            info=d['Direction294']
            identity=d.get('_id')
            if (identity and identity[3] in ('L','R') and info.get('IsActive') is True
                    and german_cabs.active_stand(d.get('Desk294'))==identity[3]):
                forward=kb('Richting +','up','W','green','W',info.get('Direction')==1)
                back=kb('Richting –','down','S','green','S',info.get('Direction')==-1)
        if p['short']=='LU 1972' and (demo or ('TubeDirection' in extra and 'TubeDirection' in d)):
            selections=tube_start(d)
            forward,center,back=selections[6],selections[5],selections[4]
        if 'ArrowHandle' in extra and 'ArrowHandle' in d:
            forward,center,back=[Key(label,icon,'green',('arrow','ArrowHandle',v),'',
                                     abs(d['ArrowHandle']-v)<.02)
                                 for label,icon,v in [('Vooruit','up',.2),('Neutraal','minus',0),('Achteruit','down',-.2)]]
        out[8:24]=[door_l,door_r,head,coach or dim,cab,wiper,horn,kb('Bel','bell','B') if steam else kb('Laag','horn','N'),
                   forward,center,back,nav('Beveiliging','warning','safety','orange'),sec[0],sec[2],sec[5],pause]
        if 'HornLow' in extra and 'HornLow' in d:out[15]=hold('Laag','horn','HornLow',*extra['HornLow'])
        if 'SequenceHorn' in extra and 'SequenceHorn' in d:
            out[15]=hold('Hoornreeks','horn','SequenceHorn',*extra['SequenceHorn'])
        if sec[6].action[:2]==('set','Bell'):out[15]=sec[6]
        if steam and (demo or direction==handles.STEAM_CUTOFF):
            out[16],out[17],out[18],out[12],out[13]=steam_cab.wheel_keys(d)
        elif steam:
            out[16:19]=[EMPTY,Key('Richting','minus','gray',detail='Geen stand'),EMPTY]
        if minimum:out[22]=minimum
        if p['freight']:out[8:10]=adj('Locrem','LocoBrake',']','[')
    if page=='licht':
        rear=light_pair('Achter','tail',duo('Achter','tail','CTRL+H','CTRL+SHIFT+H','TailLights'),('Sein achter',))
        out[8:24]=[head,dim,*rear,cab,
                   (direct.get('Meters') or toggle('Meters','gauge','I','GaugeLights')) if not steam else EMPTY,
                   (direct.get('Bijlicht') or toggle('Bijlicht','beamL','J','DitchLights')) if not steam else EMPTY,
                   (direct.get('Trap') or toggle('Treden','bulb','K','StepLights')) if not steam else EMPTY,*lamps_row]
    if page in ('opstart','techniek'):
        electric=p['kind'] in ('electric','emu','cab') and (p['region']!='US' or p['name'].startswith('NJT'))
        power=[*duo('Panto','pantograph','P','SHIFT+P','Pantograph'),*duo('HS','bolt','CTRL+P','CTRL+SHIFT+P','MCB')]
        engine=[*duo('Motor','power','Z','SHIFT+Z','Engine'),*duo('Pomp','fan','PAGEUP','SHIFT+PAGEUP','Pump')]
        out[8:24]=[toggle('Sleutel','key','CTRL+W','MasterKey'),* (power if electric else engine),
                  sec[0],sec[1],nav('Beveiliging','warning','safety','orange'),
                  *(engine if p['dual'] else [*adj('Locrem','LocoBrake',']','['),*adj('Dyn. rem','DynamicBrake','.',',')]),
                  head,cab,nav('Koppelen','link','koppelen'),nav('Rijden','train','rijden')]
        if steam:
            out[8:20]=steam_cab.practice_keys(page,d) if demo else steam_cab.keys(page,d)
        elif page=='techniek':
            out[8:16]=[*adj('Locrem','LocoBrake',']','['),*adj('Dyn. rem','DynamicBrake','.',','),
                       *duo('Handrem','brake','\\','SHIFT+\\','hand'),sec[7],sec[6]]
            if (not demo and p['region']!='NL' and
                    all(k in extra and k in d for k in ('ParkApply','ParkRelease'))):
                state=sng_parking(d)
                for idx,role,title in [(12,'ParkApply','Parkeer aan'),(13,'ParkRelease','Parkeer los')]:
                    active=state==('Vast' if idx==12 else 'Los')
                    out[idx]=Key(title,'brake','orange',('hold',role,*extra[role]),
                                 state if active or state=='…' else 'Druk',active)
            if not p['dual']:
                out[16:20]=[nav('Opstart','key','opstart'),nav('Meters','gauge','meters'),sec[0],sec[1]]
            if not demo and out[10].action[:1]==('shared_brake',):
                out[20]=Key('Dyn. los','brake-','orange',('shared_brake','Throttle',0),
                            out[10].detail,out[10].detail=='Los')
            elif (not demo and 'DynamicBrake' in extra and out[10].action
                    and out[10].action[:2]==('step','DynamicBrake')):
                release=extra['DynamicBrake'][0]
                out[20]=Key('Dyn. los','brake-','orange',('set','DynamicBrake',release),
                            out[10].detail,abs(d['DynamicBrake']-release)<.015)
        if 'MasterKey' in extra and 'MasterKey' in d and page=='opstart':
            out[8]=Key('Sleutel','key','yellow',('step','MasterKey',(0,1),1,True),
                       'In' if d['MasterKey'] else 'Uit',bool(d['MasterKey']))
        if (page=='opstart' and p['short']=='ÖBB 4024' and 'CabEnable' in extra
                and d.get('CabEnable') in (.5,1)):
            switch=d['CabEnable']
            active=d.get('CabActive')
            caption='Aan' if active is True else 'Uit' if active is False else 'Controleer'
            out[16]=Key('Stuurstand','power','orange',('set','CabEnable',.5 if switch==1 else 1),
                        caption,active is True)
            if {'BrakeHandle','BrakeValve'}<=extra.keys() and d.get('BrakeHandle') in (0,1):
                inserted=bool(d['BrakeHandle'])
                valve=d.get('BrakeValve')
                out[17]=Key('Remhendel','key','orange',('set','BrakeHandle',int(not inserted)),
                            'In' if inserted else 'Uit',inserted)
                out[18]=Key('Rijstand','brake-','orange',('set','BrakeValve',0),'Remhendel',inserted and valve==0)
                out[19]=Key('Hold','brake','orange',('set','BrakeValve',.5),'Remhendel',inserted and valve==.5)
        if (page=='opstart' and p['short'] in ('DB 766','766 TTC','BR 143','BR 111')
                and (demo or 'BrakeCutIn' in extra) and d.get('BrakeCutIn') in (0,1)):
            engaged=bool(d['BrakeCutIn'])
            out[16]=Key('Remsleutel','key','orange',('set','BrakeCutIn',int(not engaged)),
                        'Aan' if engaged else 'Uit',engaged)
            route=ranges(p,d).get('brake')
            if route:
                full=route[1][-1]
                if handles.needs_brake_reset(p,d,'TrainBrake'):
                    out[17]=Key('Max. rem','brake','gray',(),'Noodrem')
                else:
                    out[17]=Key('Max. rem','brake','orange',('set','TrainBrake',full),
                                'Remsleutel',abs(d.get('TrainBrake',-1)-full)<.015)
        if len(direction)==4 and page=='opstart':
            off=direction[3]
            is_off=abs(d['Reverser']-off)<.02
            if p['short'] in ('CTC-3','CTC-5','BR 425'):
                out[8]=Key('Sleutel','key','yellow',('set','Reverser',direction[1] if is_off else off),
                           'Uit' if is_off else 'In',not is_off)
            else:
                out[21]=Key('Richting','minus','yellow',('set','Reverser',off),'Uit',is_off)
        if demo:out[22]=Key('Rijklaar','play','yellow',('setup',),'Demo')
        if page=='opstart' and minimum:
            full=handles.VOYAGER_MAX_BRAKE
            maximum=Key('Max. rem','brake','orange',('voyager_max','CombinedHandle',full),
                        'Sleutel',abs(brake_value-full)<.01)
            out[9:13]=[minimum,*engine[:2],maximum if demo or full in d['_handles']['CombinedHandle'] else EMPTY]
            out[16:18]=engine[2:]
            if voyager_demo:
                out[21]=Key('Richting','minus','yellow',('set','VoyagerOff',1),'Uit',bool(d.get('VoyagerOff')))
        if p['short']=='LU 1972' and page=='opstart':
            out[8:24]=tube_start(d)
        if page=='opstart' and 'ArrowPlug' in extra and 'ArrowPlug' in d:
            out[8]=Key('Sleutel','key','yellow',('step','ArrowPlug',(0,1),1,True),
                       'In' if d['ArrowPlug'] else 'Uit',bool(d['ArrowPlug']))
        if (page=='opstart' and not demo and p['short'] in ('CTC-5','NJT ML','ALP-45DP','ALP-46')
                and extra.get('USCutInButton')==(1,0) and 'USCutInButton' in d):
            # The spring button cannot indicate whether the valve is cut in.
            off=d.get('BrakeOut')
            if extra.get('PantoSwitch')==(0,.5,1) and 'PantoSwitch' in d:
                # Keep all four power keys. ACSES also has a key on Rijden.
                # TSW raises the pantograph only after about four seconds.
                out[12:14]=out[11:13]
                out[10]=Key('Panto +','pantograph','blue',('hold','PantoSwitch',1,.5),'Vasthouden',d['PantoSwitch']>.75)
                out[11]=Key('Panto –','pantograph','blue',('hold','PantoSwitch',0,.5),'Vasthouden',d['PantoSwitch']<.25)
            elif p['short']=='ALP-46':
                out[10:14]=out[9:13]
            out[9]=Key('Remkraan','brake','green' if off==0 else 'yellow' if off==1 else 'gray',
                       ('hold','USCutInButton',1,0) if off==1 else (),
                       'Aan' if off==0 else 'Uit' if off==1 else 'Onbekend',off==0)
        if page=='opstart' and demo and p['short'] in rotem_practice.TRAINS and 'USCabSetup' in d:
            for i,key in rotem_practice.keys(d,SERVICE[-1]).items():out[i]=key
        if page=='opstart' and not demo and protection.startup(p['short']):
            pump='Regel./pomp' if p['short'] in ('F40PH','SD40 TTC','GP38-2','SD40-2') else (
                'Pomp' if p['short'] in ('Rotem','Palm Cloud') else 'Besturing')
            fourth=('USTraction','Tractiestroom','bolt') if p['short']=='Arrow III' else (
                    'USControl',pump,'power')
            for idx,(role,label,icon) in enumerate((
                    ('USCutIn','Remkraan','brake'),('USEngineRun','Motor aan','power'),
                    ('USGenerator','Generator','bolt'),fourth,('USCabSetup','Cabine klaar','key')),9):
                if extra.get(role)!=(0,1) or d.get(role) not in (0,1):continue
                on=bool(d[role])
                if (p['short'] in ('Rotem','Palm Cloud') and role in protection.TRI_RAIL_SWITCHES
                        and not on and d.get('USCabSetup')!=1):
                    out[idx]=Key(label,icon,'gray',(),'Cabine klaar')
                    continue
                out[idx]=Key(label,icon,'green' if on else 'yellow',() if on else ('set',role,1),
                             'Aan' if on else 'Uit',on)
        if page=='opstart' and not demo and protection.freight_valves(p['short']):
            for idx,role in ((9,'USFreight'),(13,'USLead')):
                node,levels=protection.freight_valves(p['short'])[role]
                if extra.get(role)!=levels or d.get('_nodes',{}).get(role)!=node:continue
                current=d.get(role)
                target=protection.freight_target(p['short'],role,current)
                brake=role=='USFreight'
                label='Remkraan' if brake else 'MU-2A'
                active=type(current) in (float,int) and current==(levels[1] if brake else 0)
                if active:detail='Goederen' if brake and len(levels)==3 else 'Leidend'
                elif target is not None:detail='Uit' if brake else 'Volgloc'
                elif brake and len(levels)==3 and current==levels[2]:detail='Personen'
                else:detail='Onbekend'
                out[idx]=Key(label,'brake' if brake else 'link',
                             'green' if active else 'yellow' if target is not None else 'gray',
                             ('set',role,target) if target is not None else (),detail,active)
        if (page=='opstart' and p['short'] in handles.VALVE_STOPS and not demo
                and 'TrainBrake' in d and 'TrainBrake' in d.get('_handles',{})):
            full=d['_handles']['TrainBrake'][-1]
            out[16]=Key('Dienstrem','brake','orange',('set','TrainBrake',full),'Max',abs(d['TrainBrake']-full)<.02)
            sup,off=handles.VALVE_STOPS[p['short']]
            for index,(title,v) in enumerate(zip(('Suppression','Handle off'),(sup,off)),17):
                active=full+.02<d['TrainBrake']<.94 and (d['TrainBrake']>(sup+off)/2)==(index==18)
                out[index]=Key(title,'brake','orange',('valve','TrainBrake',v),'Rem',active)
            out[19]=nav('Techniek','bolt','techniek')
        if (page=='opstart' and p['short'] in handles.LAP_BRAKES and not demo
                and 'TrainBrake' in d and 'TrainBrake' in d.get('_handles',{})):
            for j,(title,v) in enumerate(zip(('Dienstrem','Lap','Vast','Handle off'),(.6,.4,.2,.8)),16):
                out[j]=Key(title,'brake','orange',('valve' if v==.8 else 'set','TrainBrake',v),
                           'Rem',abs(d['TrainBrake']-v)<.02)
    if page in ('cabine','koppelen'):
        out[8:24]=[wiper,slower if not steam else EMPTY,cab,horn,
                   sec[6],sec[7],sec[5],pause,door_l,door_r,kb('Conducteur','bell','G'),
                   kb('Koppelen','link','CTRL+C'),kb('Losmaken','unlock','CTRL+SHIFT+C','orange'),
                   nav('Techniek','bolt','techniek'),nav('Meters','gauge','meters'),nav('Rijden','train','rijden')]
        if page=='cabine':
            if 'SequenceHorn' in extra and 'SequenceHorn' in d:
                out[18]=hold('Hoornreeks','horn','SequenceHorn',*extra['SequenceHorn'])
            out[19:21]=[nav('Koppelen','link','koppelen'),nav('Opstart','key','opstart')]
            if p['short'] in doors.TRAINS and not demo:
                # The conductor can have a door already open at the start of
                # a service. Keep the two game commands available separately.
                out[16:18]=[kb(title,icon,code,'gray',code) for title,icon,code in
                            (('Links','doorL','Y'),('Rechts','doorR','U'))]
            if p['short'] in ('BR 143','BR 111') and not demo:
                # Keep the driver's own wiper on Drive and the TSC-X.
                # The cab page follows the physical left and right windows.
                roles=('Wipers','WiperRight') if p['short']=='BR 143' else ('WiperLeft','Wipers')
                for j,role in enumerate(roles):
                    if role not in extra or role not in d:continue
                    steps=extra[role]
                    pos=closest(d[role],steps)
                    text=protection.wiper_labels(p['short'])[pos]
                    out[8+j]=Key(('Wisser L','Wisser R')[j],'wiper','cyan',
                                 ('step',role,steps,1,True),text,text not in ('Uit','Parkeer'))
            if p['short']=='SNG 3':out[18]=nav('Bestemming','map','pis','cyan')
        else:
            out[8:12]=[nav('Cabine','seat','cabine'),nav('Standen','levers','standen'),
                       *adj('Locrem','LocoBrake',']','[')]
    if page=='standen':
        routes=ranges(p,d)
        for offset,role,title,tone in [(8,'power','Tractie','green'),(16,'brake','Rem','orange')]:
            if role=='power' and power_blocked(d):
                reason='Sleutel' if d.get('MasterKey')==0 or d.get('ArrowPlug')==0 else 'Geblokkeerd'
                out[offset:offset+8]=[Key('Tractie','levers','gray',(),reason)]+[EMPTY]*7
            elif role in routes:
                # Only expose distinct notches and show their actual position.
                name,steps=routes[role]
                if handles.needs_brake_reset(p,d,name):
                    out[offset:offset+8]=[Key(title,'levers','gray',(),'Noodrem')]+[EMPTY]*7
                    continue
                last=len(steps)-1
                scale=axis_scale(p,name,steps)
                current=d.get(name)
                slots=min(last,7)
                out[offset:offset+8]=[EMPTY]*8
                for i in range(slots+1):
                    pos=round(i*last/slots)
                    amount=scale[pos] if scale else pos/last
                    cmd=axis_action(p,d,role,amount)
                    active=bool(cmd and type(current) in (float,int) and abs(cmd[2]-current)<.001)
                    if cmd and name=='Throttle' and p['short']=='ALP-46' and pos==0 and not demo:
                        active=handles.brake_index(handles.shared_brake(d),current)==0
                    if name=='TrainBrake' and pos==0 and handles.valve_not_released(p,d):
                        out[offset+i]=Key(title,'levers',tone,cmd,'Geblokkeerd')
                        continue
                    out[offset+i]=Key(title,'levers',tone,cmd,lever_detail(p,name,steps,pos),active)
            else:
                out[offset:offset+8]=[kb(title+' –','minus',relative(p,role,-1)),kb(title+' +','plus',relative(p,role,1)),
                                      Key('Stappen','levers','gray',(),'Via toets')]+[EMPTY]*5
        for index,key in german_cabs.notch_keys(d).items():out[index]=key
        if p['short']=='66 TTC' and out[29].action[:2]==('set','BrakeRocker'):
            out[16:19]=out[27:30]
    if page=='sng' and p['short']=='SNG 3':
        out[8:24]=[EMPTY]*16
        def available(name):return demo or (name in extra and name in d)
        for i,name,title in [(8,'BlindLeft','Scherm L'),(9,'BlindFront','Scherm M'),
                             (10,'BlindRight','Scherm R'),(11,'SNGInterval','Interval')]:
            if available(name):
                values=SNG[name][1]
                value=d.get(name,0.)
                detail=f'{value:.0%}' if i!=11 else str(closest(value,values)+1)+' s'
                out[i]=Key(title,'wiper' if i==11 else 'moon','cyan',('step',name,values,1,True),detail)
        out[12:16]=[wiper,slower,sec[1],nav('Bestemming','map','pis','cyan')]
        parking=sng_parking(d)
        for i,name,title,icon in [(16,'ParkApply','Parkeer aan','brake'),(17,'ParkRelease','Parkeer los','unlock'),
                                  (18,'BrakeTest','Remproef','gauge'),(19,'Cleaning','Schoonmaak','bulb'),
                                  (20,'Dispatch','Vertrek','bell')]:
            if not available(name):continue
            active=(i==16 and parking=='Vast') or (i==17 and parking=='Los')
            detail=parking if active or (i in (16,17) and parking=='…') else 'Druk'
            out[i]=Key(title,icon,'orange' if i<19 else 'blue',('hold',name,1,0),detail,active)
        out[21:24]=[nav('Licht','light','licht'),nav('Cabine','seat','cabine'),nav('Rijden','train','rijden')]
    assert len(out)==32
    return out
