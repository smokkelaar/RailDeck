"""All cab pages. Action tuples describe absolute, stepped and momentary controls."""
from dataclasses import dataclass
from math import isfinite
from simulator import (BRAKE,BRAKE_TEXT,POWER,POWER_TEXT,WIPER,THIRDS,HALVES,
                       BINARY,INTERVAL,BRIGHT,LAMPS,LIGHTS,closest)

def speed_kmh(data):
    speed=data.get('speed')
    if type(speed) in (int,float) and isfinite(speed) and abs(speed)<150:
        return abs(speed)*3.6


def limit_kmh(aid, name):
    item=aid.get(name)
    value=item.get('value') if isinstance(item,dict) else None
    return value*3.6 if type(value) in (int,float) and 0<value<150 else 0


# Position on the home screen, destination, title and pictogram. The same
# title appears beneath MENU while that page is open.
DESTINATIONS = {
    8: ('rijden', 'Rijden', 'train'),
    9: ('opstart', 'Opstart', 'key'),
    10: ('licht', 'Licht', 'light'),
    11: ('cabine', 'Cabine', 'seat'),
    14: ('techniek', 'Techniek', 'bolt'),
    15: ('koppelen', 'Koppelen', 'link'),
    16: ('standen', 'Standen', 'levers'),
    17: ('meters', 'Meters', 'gauge'),
    18: ('beeld', 'Beeld', 'camera'),
    22: ('hud', 'HUD-opties', 'hud'),
    23: ('deck', 'Deck', 'settings'),
}
PAGE_TITLES = {page: title for page, title, _ in DESTINATIONS.values()}

@dataclass(frozen=True)
class Key:
    label: str
    icon: str=''
    tone: str='blue'
    action: tuple=()
    detail: str=''
    active: bool=False
    @property
    def navigation(self):
        return bool(self.action and self.action[0] in ('page','sheet','region','fleet','config','pick','auto'))
    def display_artwork(self,pressed=False):
        from i18n import tr
        art=self.artwork(pressed)
        if self.action and self.action[0]=='language':
            return art
        label,icon,tone,detail,*flags=art
        return (tr(label),icon,tone,tr(detail),*flags)

    def artwork(self,pressed=False):
        return (self.label,self.icon,self.tone,self.detail,self.active,pressed,False,self.navigation)

def nav(label,icon,dest,tone='blue',active=False,detail=''):
    return Key(label,icon,tone,('page',dest),detail,active)

def kb(label,icon,key,tone='blue',detail='',active=False):
    return Key(label,icon,tone,('key',key),detail,active)

def hold(label,icon,n,down=1,rest=0,tone='cyan',detail=''):
    return Key(label,icon,tone,('hold',n,down,rest),detail)

def atb_switch(d):
    fuse=d.get('ATBFuse')
    if fuse is None:return Key('ATB aan','warning','orange',('enable_atb',),'–')
    if d.get('atbstop'):return Key('ATB','warning','red',('enable_atb',),'Ingreep',True)
    if fuse<.5:return Key('ATB aan','warning','orange',('enable_atb',),'Uit')
    active=d.get('atbrun')
    if active is None:active=d.get('atb',{}).get('bIsActive',False)
    if active:return Key('ATB','check','green',('enable_atb',),'Actief',True)
    if d.get('atbon') is False:info='Voeding'
    elif d.get('atbcab') is False:info='Kies rijden'
    elif d.get('atbcut') is False:info='Niet in'
    else:info='Stand-by'
    return Key('ATB','warning','orange',('enable_atb',),info)

def layout(page,d,status='Offline',running=False,brightness=68):
    live=bool(d)
    def val(n,steps,names):
        return str(names[closest(d[n],steps)]) if n in d else ''
    def on(n):return d.get(n,0)>.5
    def num(n,scale=1,dec=0,suffix=''):
        return f'{d[n]*scale:.{dec}f}'+suffix if n in d else '–'
    def toggle(label,icon,n,tone='cyan',labels=('Uit','Aan')):
        return Key(label,icon,tone,('step',n,BINARY,1,True),val(n,BINARY,labels),on(n))
    def choose(label,icon,n,v,tone='blue',detail=''):
        return Key(label,icon,tone,('set',n,v),detail,n in d and abs(d[n]-v)<.04)
    def step(label,icon,n,steps,i,detail='',tone='cyan',cycle=False):
        return Key(label,icon,tone,('step',n,steps,i,cycle),detail)
    def preset(label,icon,name,tone='yellow'):
        return Key(label,icon,tone,('lights',name),'',all(n in d and abs(d[n]-v)<.15 for n,v in zip(LAMPS,LIGHTS[name])))
    def door(side):
        left=side=='L'
        opened=any(d.get('PassengerDoor_'+end+side,0)>.15 for end in 'FB')
        return kb('Links' if left else 'Rechts','door'+side,'Y' if left else 'U','green',
                  ('Open' if opened else 'Dicht') if live else 'Deuren',opened)
    def meter(label,icon,n,tone='cyan',scale=1,dec=0,suffix=''):
        return Key(label,icon,tone,(),num(n,scale,dec,suffix))
    coach=Key('Reizigers','bulb','yellow',('step','TrainLights',BINARY,1,True),
              ('Aan' if d.get('lit') else 'Geen voed.' if on('TrainLights') else 'Uit') if live else '',bool(d.get('lit')))
    cab=toggle('Cabine\nlicht','cab','CabLight','yellow')
    gauges=toggle('Meters','gauge','GaugeLights','yellow')
    white=preset('Frontsein','light','front')
    release=hold('ATB vrij','unlock','ATBRelease',tone='orange',detail='Ingreep' if d.get('atbstop') else '')
    atbkey=atb_switch(d)
    # TSW's max permitted speed includes an overspeed margin. The cab lamp
    # uses HUD_MaxSpeed and can show a different value from the track limit.
    code=d.get('atbhud',0)*3.6
    if d.get('atbstop'):
        atbmeter=Key('Ingreep','warning','red',(),'ATB',True)
    elif d.get('atbrun') and 0<code<300:
        atbmeter=Key(str(round(code)),'','green',(),'ATB')
    else:
        info='Actief' if d.get('atbrun') else atbkey.detail
        atbmeter=Key(info or '–','','green' if d.get('atbrun') else 'orange',(),'ATB')
    direction=[choose(label,icon,'Reverser',v,'green') for label,icon,v in [('Vooruit','up',1),('Neutraal','minus',.5),('Achteruit','down',0)]]
    pin=hold('Rempen','unlock','BrakeKey',tone='orange',detail=('Vast' if d.get('pin') else 'Vrij') if live else '')
    power=val('Throttle',POWER,POWER_TEXT)
    brake='Vast' if d.get('pin') else val('TrainBrake',BRAKE,BRAKE_TEXT)
    pause=kb('Pauze','pause','ESC','gray')
    throttle0=choose('Nul','power','Throttle',0,'green')
    aid=d.get('limit') if isinstance(d.get('limit'),dict) else {}
    vmax=limit_kmh(aid,'speedLimit')
    speed=speed_kmh(d)
    over=speed is not None and 0<vmax<speed-.5
    digits='–' if speed is None else (f'{speed:.0f}' if speed>=10 or speed<.1 else f'{speed:.1f}')
    limit=str(round(vmax)) if 0<vmax<501 else '–'
    keys=[
        nav('Menu','menu','menu','yellow',True,PAGE_TITLES.get(page,'')),
        nav(digits if live else 'Snelheid',
            '' if live else 'speed','meters','red' if over else 'cyan',over,'km/h'),
        nav(limit if live else 'Baanvak','' if live else 'gauge','meters','orange',False,'Limiet'),
        nav('Opstart','key','opstart','blue',page in ('opstart','techniek','koppelen')),
        nav('Licht','light','licht','yellow',page=='licht'),
        nav('Cabine','seat','cabine','blue',page=='cabine'),
        nav('Standen','levers','standen','purple',page=='standen'),
        nav('Beeld','camera','beeld','blue',page in ('beeld','hud'))
    ]
    if page=='menu':
        # Two separate groups, no duplicate page links on the instruments.
        blank=Key('')
        keys=[blank]*24
        keys[0]=Key('Menu','menu','yellow',(),status)
        keys[1]=Key(digits,'','red' if over else 'cyan',(),'km/h',over)
        keys[2]=Key(limit,'','orange',(),'Limiet')
        keys[3]=atbmeter
        if not live and not running:
            keys[7]=Key('Start TSW','play','green',('launch',), '',True)
        for i,(dest,title,icon) in DESTINATIONS.items():
            tone='yellow' if dest=='rijden' else 'purple' if i%8>=6 else 'blue'
            keys[i]=nav(title,icon,dest,tone,dest=='rijden')
    elif page=='rijden':
        keys += [door('L'),door('R'),white,coach,cab,
            step('Wissers','wiper','Wipers',THIRDS,1,val('Wipers',THIRDS,WIPER),'cyan',True),
            hold('Hoog','horn','HornHigh'),hold('Laag','horn','HornLow'),
            *direction,choose('Rem 7','brake','TrainBrake',.8,'orange'),atbkey,release,
            hold('Treindienst','link','ContactSignaller'),pause]
    elif page=='opstart':
        keys += [toggle('Sleutel','key','MasterKey','yellow',('Uit','In')),
            choose('Rijden','play','MainModeSelector',0,'green'),
            choose('Uit','power','MainModeSelector',1/3,'gray'),
            choose('Parkeren','stop','MainModeSelector',2/3),
            Key('Basis aan','train','yellow',('setup',),'Demo' if d.get('demo') else 'Houd 1 sec'),
            step('Compressor','fan','Compressor',HALVES,1,val('Compressor',HALVES,['Hand','Uit','Auto']),'blue',True),
            toggle('Treinspan.','bolt','TrainVoltageSupply','yellow'),toggle('EP-rem','brake','EPBrakeSwitch','orange'),
            pin,atbkey,toggle('Dodeman','check','DeadManFuse','orange'),
            white,coach,gauges,toggle('Verwarming','fan','TrainHeating'),
            nav('Techniek','next','techniek','purple')]
    elif page=='licht':
        keys += [white,preset('Sluitsein','tail','sluit','red'),preset('Seinen uit','moon','donker','gray'),preset('Topsein','light','top'),
            step('Links','beamL',LAMPS[0],HALVES,1,val(LAMPS[0],HALVES,['Rood','Uit','Wit']),'yellow',True),
            toggle('Midden','light',LAMPS[1],'yellow'),
            step('Rechts','beamR',LAMPS[2],HALVES,1,val(LAMPS[2],HALVES,['Rood','Uit','Wit']),'yellow',True),
            hold('Front dim','moon','HeadlightsDimmer',tone='yellow'),
            coach,cab,toggle('Bij deur','bulb','CabLightDoor','yellow'),gauges,
            toggle('Melders','sun','IndicatorBrightness','yellow',('Normaal','Gedimd')),
            *[step('Meters','minus' if i<0 else 'plus','GaugeLightDimmer',BRIGHT,i,num('GaugeLightDimmer',100,0,'%'),'yellow') for i in [-1,1]],
            Key('Nachtrit','moon','purple',('night',))]
    elif page=='cabine':
        keys += [*[choose(x,'wiper','Wipers',v,'cyan') for v,x in zip(THIRDS,WIPER)],
            *[step('Interval','minus' if i<0 else 'plus','WiperIntervalTime',INTERVAL,i,val('WiperIntervalTime',INTERVAL,range(1,7))) for i in [-1,1]],
            hold('Bel test','bell','DoorBuzzer',0,.5),hold('Bel reset','reset','DoorBuzzer',1,.5),
            *[toggle('Rol '+l,'moon','Blind'+side,'blue',('Op','Neer')) for l,side in [('links','Left'),('voor','Front'),('rechts','Right')]],
            step('Rol boven','moon','BlindTop',INTERVAL,1,num('BlindTop',100,0,'%'),'blue',True),
            toggle('Binnendeur','doorL','CabDoorInt','blue',('Dicht','Open')),
            toggle('Buitendeur','doorR','CabDoorExt','blue',('Dicht','Open')),
            toggle('Bijrijder','seat','SecondmanSeat','blue',('In','Uit')),
            nav('Techniek','next','techniek','purple')]
    elif page=='techniek':
        keys += [hold('Panto op','pantograph','Pantograph',1,.5),hold('Panto neer','pantograph','Pantograph',0,.5),
            toggle('Stroomafn.','pantograph','PantographSelector','blue',('1','2')),
            toggle('Hulpcomp.','fan','PantographCompressor'),
            hold('HS dicht','bolt','MCB',1,.5),hold('HS open','bolt','MCB',0,.5),
            choose('Comp. auto','fan','Compressor',1),choose('Comp. uit','fan','Compressor',.5),
            hold('Handrem +','brake+','HandbrakeController',1,.5,'orange',num('hand',100,0,'%')),
            hold('Handrem –','brake-','HandbrakeController',0,.5,'orange',num('hand',100,0,'%')),
            step('Lijnstroom','bolt','Lijnstoom',(0,.25,.5,.75,1),1,val('Lijnstoom',(0,.25,.5,.75,1),['0','Normaal','Lager','Normaal','Lager']),'blue',True),
            hold('Tractie laag','down','TracieVerlaging'),hold('Vrijgeven','unlock','UnlockControls'),
            nav('Koppelen','link','koppelen','purple'),nav('Meters','gauge','meters'),nav('Opstart','back','opstart')]
    elif page=='koppelen':
        keys += [hold('Pedaal','down','UncouplePedal',tone='orange'),
            toggle('Ontkoppel\nkraan','link','UncoupleValve','orange',('Dicht','Open')),
            hold('Deur links','doorL','PassengerDoorsSelector',0,.5),hold('Deur rechts','doorR','PassengerDoorsSelector',1,.5),
            choose('Reinigen','bulb','MainModeSelector',1),choose('Comp. hand','fan','Compressor',0),
            hold('Contact','link','ContactSignaller'),nav('Techniek','back','techniek'),
            atbkey,choose('ATB uit','stop','ATBFuse',0,'orange'),choose('Rem 7','brake','TrainBrake',.8,'orange'),release,
            hold('Dodeman\nknop','check','DeadmanButton'),pin,hold('Seinpost','link','ContactSignaller'),pause]
    elif page=='standen':
        keys=keys[:3]+[atbmeter]+[choose(f'Tractie\n{x}','','Throttle',v,'green') for x,v in zip(POWER_TEXT,POWER)]
        keys += [choose('Rem\n'+str(i),'','TrainBrake',BRAKE[i+2],'orange') for i in range(1,8)]
        keys += [hold('Vullen','brake','TrainBrake',.2,.3,'orange')]
    elif page=='beeld':
        keys += [kb(l,i,k) for l,i,k in [
            ('Cabine','cab','1'),('Buiten 1','camera','2'),('Buiten 2','camera','3'),('Reiziger','seat','5'),
            ('Vrij','camera','8'),('Kaart','map','9'),('Camera’s','menu','0'),('Herstel','reset','CTRL+0'),
            ('Vorige','prev','LEFT'),('Volgende','next','RIGHT'),('Dienst','menu','T'),('Interacties','link','TAB'),
            ('HUD','gauge','F1'),('Fotomodus','camera','SHIFT+SPACE')]]
        keys += [nav('HUD opties','next','hud','purple'),pause]
    elif page=='hud':
        keys += [kb(l,'gauge','CTRL+'+str(i)) for i,l in enumerate(['Opdracht','Snelheid','Sein','Markering','Kompas','Score','Stopplek','Cursor'],1)]
        keys += [kb('Vorige cab','prev','CTRL+-'),kb('Volg. cab','next','CTRL+='),kb('Buiten <','left','CTRL+LEFT'),
                 kb('Buiten >','right','CTRL+RIGHT'),kb('FPS','speed','F3'),kb('HUD','gauge','F1'),nav('Beeld','back','beeld'),pause]
    elif page=='meters':
        # TSW can send the placeholder Clear even when there is no signal.
        seen=aid.get('signalSeen',bool(d.get('demo'))) is True
        aspect=aid.get('signalAspectClass') if seen else ''
        if not isinstance(aspect,str):aspect=''
        raw=aid.get('distanceToSignal') if seen else None
        distance=raw/100 if type(raw) in (int,float) and isfinite(raw) else 0
        nxt=limit_kmh(aid,'nextSpeedLimit')
        keys += [meter('Treinleiding','gauge','BP','cyan',1,1,' bar'),meter('Remcilinder','brake','BrakeCylinder1','orange',1,1,' bar'),
            meter('Hoofdlucht','gauge','MR','cyan',1,1,' bar'),meter('Handrem','brake','hand','orange',100,0,'%'),
            meter('Spanning','bolt','volts','yellow',1,0,' V'),meter('Stroom','power','amps','yellow',1,0,' A'),
            Key('Tractie','lock' if d.get('lock') else 'unlock','orange' if d.get('lock') else 'green',(),('Geblok.' if d.get('lock') else 'Vrij') if live else '–'),pin,
            Key('Sein','light',{'Stop':'red','Clear':'green','':'gray'}.get(aspect,'orange'),(),{'Stop':'Stop','Clear':'Vrij','Approach':'Naderen'}.get(aspect,aspect[:10] or '–')),
            Key('Afstand','right','blue',(),f'{distance:.0f} m' if distance>0 else '–'),
            Key('Volgend','speed','blue',(),f'{nxt:.0f} km/h' if 0<nxt<500 else '–'),
            atbmeter,
            atbkey,release,nav('Deck','settings','deck'),pause]
    elif page=='deck':
        keys += [Key('Start TSW','play','green',('launch',),'Actief' if running else 'Met API'),
            Key('Verbinding','link','green' if live else 'orange',(),status,live),
            Key('Dimmen','moon','blue',('bright',-10),str(brightness)+'%'),
            Key('Helderder','sun','blue',('bright',10),str(brightness)+'%'),
            nav('Techniek','bolt','techniek'),nav('Koppelen','link','koppelen'),nav('Meters','gauge','meters'),
            Key('Deck uit','stop','red',('exit',),'Houd 2 sec'),
            kb('Links','left','LEFT'),kb('Omhoog','up','UP'),kb('Omlaag','down','DOWN'),kb('Rechts','right','RIGHT'),
            kb('Kiezen','check','ENTER','green'),kb('Terug','back','ESC'),kb('Kaart','map','9'),nav('Rijden','train','rijden','yellow')]
    else: raise ValueError(page)
    keys += [step('Tractie','minus','Throttle',POWER,-1,power,'green'),step('Tractie','plus','Throttle',POWER,1,power,'green'),
             throttle0,step('Rem losser','brake-','TrainBrake',BRAKE[2:-1],-1,brake,'orange'),
             step('Rem meer','brake+','TrainBrake',BRAKE[2:-1],1,brake,'orange'),
             choose('Rem los','brake','TrainBrake',.3,'orange'),
             kb('Dodeman','check','Q','yellow',active=bool(d.get('alerter',{}).get('AleterState'))),
             Key('Noodrem','emergency','red',('emergency',),'',brake=='Nood')]
    assert len(keys)==32,(page,len(keys))
    return keys
