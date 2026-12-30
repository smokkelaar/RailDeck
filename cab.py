"""Shared actions and 8×4 layout for keyboard, calibrated API and practice cabs."""
from layout import Key,nav,kb,layout,PAGE_TITLES
from profiles import CATALOG,GROUPS,UNKNOWN
from simulator import POWER,BRAKE,closest
import lamps,handles

EMPTY=Key('')
TONES={'NL':'yellow','DE':'cyan','AT':'red','GB':'purple','US':'green'}
PAGES={**PAGE_TITLES,'menu':'Hoofdmenu','fleet':'Trein kiezen','safety':'Beveiliging'}
LOCO=tuple(i/8 for i in range(9))
SERVICE=tuple(i/8 for i in range(8))
TSC_MAP={'ack':('safety',10),'release':('safety',11),'override':('safety',12),
         'horn':('rijden',14),'sand':('safety',15),'doors_l':('rijden',8),'doors_r':('rijden',9),
         'lights':('rijden',10),'wiper':('rijden',13),'safety':('safety',8),'emergency':('rijden',31)}

def fleet(region,selection):
    out=[EMPTY]*32
    out[0]=nav('Menu','menu','menu','yellow')
    for i,area in enumerate(GROUPS,1):
        out[i]=Key(GROUPS[area],'map',TONES[area],('region',area),area,area==region)
    out[6]=Key('Auto','link','green',('auto',),'TSW 7')
    out[7]=Key('TSC-X','levers','purple',('config',),'Instellen')
    for i,p in enumerate((p for p in CATALOG if p['region']==region),8):
        out[i]=Key(p['short'],'train',TONES[region],('pick',p['name']),p['tag'],p is selection)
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
    return {role:(k,h[k]) for role,k in [('power','Throttle'),('brake','TrainBrake')] if k in h}

def normalized(p,d):
    result={}
    for role,(name,steps) in ranges(p,d).items():
        if isinstance(d.get(name),(float,int)):
            result[role]=closest(d[name],steps)/(len(steps)-1)
    return result

def axis_action(p,d,role,amount):
    route=ranges(p,d).get(role)
    if not route:return ()
    name,steps=route
    pos=round(max(0,min(1,amount))*(len(steps)-1))
    if name=='CombinedHandle':
        # Returning an unused lever to zero must never release the other one.
        other='brake' if role=='power' else 'power'
        if normalized(p,d).get(other,0)>0 and (pos==0 or role=='power'):return ()
    return ('set',name,steps[pos])

def relative(p,role,delta):
    return {'power':('D','A'),'brake':(('A','D') if p['combined'] else (';',"'")),
            'loco':('[',']')}[role][int(delta>0)]

def drive(p,d):
    routes=ranges(p,d)
    def lever(role,i):
        power=role=='power'
        color='green' if power else 'orange'
        icon=('minus','plus','power') if power else ('brake-','brake+','brake')
        label=('Tractie','Tractie','Nul') if power else ('Rem losser','Rem meer','Rem los')
        n={-1:0,1:1,0:2}[i]
        if role not in routes:
            if not i:return Key('Combi' if p['combined'] else ('Tractie' if power else 'Rem'),'levers','gray',(),'Via toets')
            return kb(label[n],icon[n],relative(p,role,i),color,'Combi' if p['combined'] else 'Toets')
        name,steps=routes[role]
        scale=normalized(p,d).get(role,0.)
        cmd=('step',name,steps,i,False) if i else ('set',name,steps[0])
        if name=='CombinedHandle' and scale==0:
            other='brake' if power else 'power'
            if normalized(p,d).get(other,0)>0:
                if i<=0 or power:cmd=()
        return Key(label[n],icon[n],color,cmd,f'{scale:.0%}',not i and scale==0)
    return [lever(r,i) for r in ('power','brake') for i in (-1,1,0)]+[
            kb('Bevestig','check','Q','yellow',active=bool(d.get('warning'))),
            Key('Noodrem','emergency','red',('emergency',),'',bool(d.get('demo') and d.get('TrainBrake')==1))]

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
            override=layout('koppelen',d)[17]
        elif not demo:free=EMPTY
    elif not demo:free=EMPTY
    if s=='Geen':switch=dead=EMPTY
    return [switch,dead,ack,free,override,kb('Seinpost','link','CTRL+G'),kb('Bel','bell','B'),kb('Zand','down','X'),
            kb('DRA','reset','PAGEDOWN') if s=='AWS' else EMPTY,kb('Alert','check','Q','yellow'),
            nav('Opstart','key','opstart'),nav('Rijden','train','rijden'),nav('Meters','gauge','meters'),
            nav('Licht','light','licht'),nav('Cabine','seat','cabine'),kb('Pauze','pause','ESC','gray')]

def extra_lights(p,d):
    if d.get('demo'):
        items=lamps.for_cab(p['aliases'][0],'F')
    else:
        items={k:(d['_nodes'][k],steps) for k,steps in d.get('_lamps',{}).items() if k in d}
    result=[]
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
        result.append(Key(title,'bulb','yellow',cmd,desc,len(steps)>1 and value>.5))
    return (result+[EMPTY]*8)[:8]

def build(page,p,d,status='Offline',level=65):
    demo=d.get('demo',False)
    connected=bool(d)
    common=page in ('menu','meters','deck','beeld','hud','rijden')
    base=page if page!='safety' and (common or p['icm']) else 'rijden'
    out=layout(base,d,status,connected,level)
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
        out[12]=nav('Beveiliging','warning','safety','orange')
        out[13]=pause if demo else EMPTY
        out[19]=Key('Afstand','map','green',(),f"{d.get('km',0):.2f} km") if demo else EMPTY
        out[20]=Key('Treintype','train',TONES.get(p['region'],'blue'),(),p['short']) if connected else EMPTY
        out[21]=Key('Maximum','speed','cyan',(),str(p['vmax'])+' km/h') if demo else EMPTY
    elif page=='deck':
        out[8]=demo_key
        out[9]=auto
        out[12]=cfg
        out[13]=Key('Opnieuw','reset','yellow',('pick',p['name']),'Demo') if demo else Key('Start TSW','play','green',('launch',))
    elif page=='safety':out[8:24]=sec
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
        return [button(title+' +',icon,inc,'',color,('set',name,1)),
                button(title+' –',icon,dec,'',color,('set',name,0))]
    def adj(title,name,up,down):
        return [button(title,icon,k,'','orange',('step',name,LOCO,n,False))
                for icon,k,n in [('minus',down,-1),('plus',up,1)]]
    lamps_row=extra_lights(p,d)
    coach=next((k for k in lamps_row if k.label in ('Reizigers','Treinlicht')),None)
    cab=toggle('Cabine','cab','L','CabLight')
    head=kb('Front +','light','H','yellow')
    dim=kb('Front –','moon','SHIFT+H','yellow')
    steam=p['kind']=='steam'
    wiper=kb('Wissers +','wiper','V')
    horn=kb('Tyfoon','horn','SPACE','cyan')
    door_l=button('Links','doorL','Y','PassengerDoor_FL','green')
    door_r=button('Rechts','doorR','U','PassengerDoor_FR','green')
    if p['freight']:door_l=door_r=EMPTY
    if steam:cab=wiper=EMPTY
    if page=='rijden':
        forward=kb('Richting +','up','W','green')
        back=kb('Richting –','down','S','green')
        center=nav('Standen','levers','standen')
        if demo:
            forward,center,back=[Key(label,icon,'green',('set','Reverser',v),'',v==d.get('Reverser'))
                               for label,icon,v in [('Vooruit','up',1),('Neutraal','minus',.5),('Achteruit','down',0)]]
        out[8:24]=[door_l,door_r,head,coach or dim,cab,wiper,horn,kb('Bel','bell','B') if steam else kb('Laag','horn','N'),
                   forward,center,back,nav('Beveiliging','warning','safety','orange'),sec[0],sec[2],sec[5],pause]
        if p['freight']:out[8:10]=adj('Locrem','LocoBrake',']','[')
    if page=='licht':
        out[8:24]=[head,dim,*duo('Achter','tail','CTRL+H','CTRL+SHIFT+H','TailLights'),
                   cab,toggle('Meters','gauge','I','GaugeLights') if not steam else EMPTY,
                   toggle('Bijlicht','beamL','J','DitchLights') if not steam else EMPTY,
                   toggle('Treden','bulb','K','StepLights') if not steam else EMPTY,*lamps_row]
    if page in ('opstart','techniek'):
        electric=p['kind'] in ('electric','emu','cab') and (p['region']!='US' or p['name'].startswith('NJT'))
        power=[*duo('Panto','pantograph','P','SHIFT+P','Pantograph'),*duo('HS','bolt','CTRL+P','CTRL+SHIFT+P','MCB')]
        engine=[*duo('Motor','power','Z','SHIFT+Z','Engine'),*duo('Pomp','fan','PAGEUP','SHIFT+PAGEUP','Pump')]
        out[8:24]=[toggle('Sleutel','key','CTRL+W','MasterKey'),* (power if electric else engine),
                  sec[0],sec[1],nav('Beveiliging','warning','safety','orange'),
                  *(engine if p['dual'] else [*adj('Locrem','LocoBrake',']','['),*adj('Dyn. rem','DynamicBrake','.',',')]),
                  head,cab,nav('Koppelen','link','koppelen'),nav('Rijden','train','rijden')]
        if steam:out[8:20]=[toggle('Cilinders','fan','C','Drain'),toggle('Vuurdeur','bulb','F','Firebox'),
                            *adj('Blazer','Blower','N','SHIFT+N'),*adj('Ejector','Valve','J','SHIFT+J'),
                            *adj('Klep','Damper','M','SHIFT+M'),*adj('Injectie','Steam','I','O'),
                            *adj('Watertoev.','Water','K','L')]
        elif page=='techniek':
            out[8:16]=[*adj('Locrem','LocoBrake',']','['),*adj('Dyn. rem','DynamicBrake','.',','),
                       *duo('Handrem','brake','\\','SHIFT+\\','hand'),sec[7],sec[6]]
        if demo:out[22]=Key('Rijklaar','play','yellow',('setup',),'Demo')
    if page in ('cabine','koppelen'):
        out[8:24]=[wiper,kb('Wissers –','wiper','SHIFT+V') if not steam else EMPTY,cab,horn,
                   sec[6],sec[7],sec[5],pause,door_l,door_r,kb('Conducteur','bell','G'),
                   kb('Koppelen','link','CTRL+C'),kb('Losmaken','unlock','CTRL+SHIFT+C','orange'),
                   nav('Techniek','bolt','techniek'),nav('Meters','gauge','meters'),nav('Rijden','train','rijden')]
    if page=='standen':
        for offset,role,title,tone in [(8,'power','Tractie','green'),(16,'brake','Rem','orange')]:
            if role in ranges(p,d):
                for i in range(8):
                    amount=i/7
                    cmd=axis_action(p,d,role,amount)
                    out[offset+i]=Key(title,'levers',tone,cmd,f'{amount:.0%}',bool(cmd and cmd[2]==d.get(cmd[1])))
            else:
                out[offset:offset+8]=[kb(title+' –','minus',relative(p,role,-1)),kb(title+' +','plus',relative(p,role,1)),
                                      Key('Stappen','levers','gray',(),'Via toets')]+[EMPTY]*5
    assert len(out)==32
    return out
