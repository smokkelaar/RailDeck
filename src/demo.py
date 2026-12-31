"""Self-contained practice cab. Time advances only through tick(), in seconds.

The physics and protection are illustrative. No simulator connection, keyboard
input, wall clock, background worker or USB device is used here.
"""
from math import exp, isfinite

if __package__:
    from . import rotem_practice
else:
    import rotem_practice


_LAMPS = ('HeadLightLeft', 'HeadLightCenter', 'HeadLightRight')
_LIGHTS = {'front': (1, 1, 1), 'sluit': (0, 0, 0),
           'donker': (.5, 0, .5), 'top': (.5, 1, .5)}
_ICM_BRAKE = (.3, .4, .467, .534, .601, .668, .735, .8)
_SERVICE = tuple(n / 8 for n in range(8))
_PARKED = {'Reverser', 'MasterKey', 'MainModeSelector', 'CabDoorExt', 'VoyagerOff',
           'PassengerDoorsSelector', 'ATBFuse', 'UncoupleValve', 'UncouplePedal',
           'BrakeKey', 'HandbrakeController','TubeKey','TubeControl','TubeDirKey',
           'TubeDirection','TubeDeadman','BrakeCutIn'}
_CONTROLS = """CabLight CabLightDoor TrainHeating Wipers WiperIntervalTime
IndicatorBrightness PantographSelector PantographCompressor Lijnstoom
BlindLeft BlindFront BlindRight BlindTop CabDoorInt CabDoorExt SecondmanSeat
PassengerDoor_FL PassengerDoor_FR PassengerDoor_BL PassengerDoor_BR
DeadManFuse ATBFuse UncoupleValve HornHigh HornLow Sander LocoBrake
DynamicBrake BrakeKey ATBRelease DeadmanButton Bell""".split()


def _clamp(value):
    return max(0., min(1., value))


class Demo:
    """Local, deterministic state for one selected train profile."""

    def __init__(self, profile):
        self.profile = dict(profile)
        self.icm = bool(profile.get('icm'))
        self.rotem = profile.get('short') in rotem_practice.TRAINS
        self.freight = bool(profile.get('freight'))
        self.kind = profile.get('kind', 'emu')
        self.vmax = max(10, float(profile.get('vmax') or 140))
        self.brakes = _ICM_BRAKE if self.icm else _SERVICE
        self.power = tuple(n / 11 for n in range(12))
        self.electric = self.kind in ('emu', 'electric', 'cab')
        self.accel = {'emu': 1.12, 'electric': .98, 'diesel': .80, 'dmu': .88,
                      'steam': .55, 'metro': 1.34, 'cab': .93}.get(self.kind, .88)
        if self.freight:
            self.accel *= .55
        self._held = {}
        self._power_keys = {}
        self._overspeed = self._unanswered = 0.
        self._s = dict.fromkeys(_CONTROLS, 0.)
        self._s.update(vehicle='demo:' + profile.get('name', 'Trein'),
                       speed=0., distance=0., km=0., paused=False, demo=True,
                       safety_name=profile.get('safety', ''), atbstop=False,
                       BrakeCylinder1=0., MR=9., BP=5., hand=0., pin=False,
                       DoorBuzzer=.5, PassengerDoorsSelector=.5, camera='1')
        self._s['class'] = profile.get('name', 'Trein')
        self._ready()
        self._update()

    @property
    def snapshot(self):
        return self._s

    def _ready(self):
        d = self._s
        for name,rest in self._held.values():
            d[name] = rest
        self._held.clear()
        self._overspeed = self._unanswered = 0.
        d.update(Throttle=0., TrainBrake=self.brakes[0], LocoBrake=0.,
                 DynamicBrake=0., Reverser=1., MasterKey=1., MainModeSelector=0.,
                 EPBrakeSwitch=1., Compressor=1., TrainVoltageSupply=1.,
                 TrainLights=float(not self.freight), GaugeLights=1.,
                 GaugeLightDimmer=1., Pantograph=1., MCB=1., hand=0.,
                 pin=False, HandbrakeController=.5, CabDoorExt=0.,
                 paused=False, atbstop=False, BrakeCylinder1=0., BP=5.,
                 HornHigh=0., HornLow=0., BrakeKey=0., ATBRelease=0.)
        for side in ('FL', 'FR', 'BL', 'BR'):
            d['PassengerDoor_' + side] = 0.
        if self.profile.get('short')=='XC 220':
            d['VoyagerOff']=False
        if self.profile.get('short')=='8F TTC':
            from steam_cab import ROLES
            d.update(dict.fromkeys(ROLES,0.))
            d.update(SteamWheel=75.,SteamSand=0.)
        d['Bell']=0
        if self.rotem:
            rotem_practice.ready(d)
        if self.profile.get('short') in ('DB 766','766 TTC'):
            d['BrakeCutIn']=1
        if self.profile.get('short')=='LU 1972':
            d.update(TubeKey=1.,TubeControl=1.,TubeDirKey=1.,TubeDeadman=1.,
                     TubeDirection=.3333,TubeBrake=0.)
        self._lights('front')

    def _lights(self, mode):
        d = self._s
        d.update(zip(_LAMPS, _LIGHTS[mode]))
        d['Headlights'] = {'front': 1., 'top': .5}.get(mode, 0.)
        d['TailLights'] = float(mode == 'sluit')

    def _update(self):
        """Publish the same units as the cab instruments and driver aid."""
        d = self._s
        position = d['distance']
        d['km'] = position / 1000
        # A repeating demonstration line with a faster open section in between.
        speeds = (60, 80, 130, self.vmax, 80, 40)
        lengths = (550, 850, 1700, max(2300, self.vmax**2 / 16), 1300, 550)
        point = position % sum(lengths)
        for i, length in enumerate(lengths):
            if point < length:
                break
            point -= length
        limit = min(speeds[i], self.vmax)
        next_limit = min(speeds[(i+1) % len(speeds)], self.vmax)
        distance = length - point
        d['limit'] = dict(speedLimit={'value': limit/3.6},
                          nextSpeedLimit={'value': next_limit/3.6},
                          distanceToSignal=distance*100,
                          signalAspectClass='Approach' if next_limit < limit else 'Clear')
        d['limit_kmh'] = limit
        powered = not self.electric or min(d['Pantograph'], d['MCB']) > .5
        supply = powered and d['TrainVoltageSupply'] > .5
        cab = d['MasterKey'] > .5 and d['MainModeSelector'] < .1 and d.get('BrakeCutIn',1)>.5
        if self.rotem and rotem_practice.missing(d):
            cab = False
        if 'TubeKey' in d:
            cab=cab and all(d[n]>.5 for n in ('TubeKey','TubeControl','TubeDirKey','TubeDeadman'))
            if d['TrainBrake']>=.98:d['TubeBrake']=-.7777
            elif d['TubeBrake']>=-.46:d['TubeBrake']=-.4444*d['TrainBrake']/self.brakes[-1]
        d['lit'] = supply and d['TrainLights'] > .5
        d['doors'] = any(d['PassengerDoor_'+k] > .15 for k in ('FL','FR','BL','BR'))
        if self.profile.get('combined') and d['TrainBrake'] > self.brakes[0]:
            # The two practice levers represent one cab handle. Braking
            # cancels traction, including repeats of an already held key.
            d['Throttle'] = 0.
            for index in self._power_keys:
                self._power_keys[index] = False
        d['lock'] = bool(d['doors'] or d['CabDoorExt'] or d['hand'] > .01
                         or d['atbstop'] or d['BrakeCylinder1'] > .1
                         or d['TrainBrake'] > self.brakes[0] + .01
                         or d['LocoBrake'] > .01 or d['DynamicBrake'] > .01
                         or d['Reverser'] == .5 or not (supply and cab))
        notch = 0 if d['lock'] else d['Throttle']
        d['amps'] = (notch - .65*d['DynamicBrake']) * 950
        d['volts'] = (1500 if self.icm else 25000 if self.electric else
                      750 if self.kind == 'metro' else 24) if supply else 0
        d['atbcut'] = d['ATBFuse'] > .5
        d['atbcab'] = cab
        d['atbon'] = supply
        active = d['atbcut'] and cab and supply
        d['atbrun'] = d['safety'] = active
        d['atbspeed'] = abs(d['speed'])
        d['atbhud'] = limit / 3.6 if active else 0.
        d['atb'] = {'bIsActive': active, 'MaxSpeed_ms': (limit+3)/3.6 if active else 0.}
        d['warning'] = ('Ingreep' if d['atbstop'] else 'Remmen' if self._overspeed
                        else 'Dodeman' if self._unanswered >= 25 else '')
        d['alerter'] = {'AleterState': bool(d['warning']), 'AlerterState': bool(d['warning'])}

    def tick(self, dt_seconds):
        if not isfinite(dt_seconds) or dt_seconds <= 0 or self._s['paused']:
            return
        # Substeps keep braking and warnings consistent across different UI rates.
        remaining = dt_seconds
        while remaining > 1e-8:
            h = min(.1, remaining)
            self._advance(h)
            remaining -= h
            self._update()

    def _advance(self, dt):
        d = self._s
        speed = abs(d['speed'])
        if d['safety'] and speed*3.6 > d['limit_kmh'] + 3:
            self._overspeed += dt
        else:
            self._overspeed = 0.
        if d['DeadManFuse'] > .5 and speed > .5:
            self._unanswered += dt
        else:
            self._unanswered = 0.
        if self._overspeed >= 5 or self._unanswered >= 30:
            d['atbstop'] = True
            self._emergency()
        d['hand'] = _clamp(d['hand'] + (d['HandbrakeController']-.5)*dt)
        handle = d['TrainBrake']
        emergency = handle >= .98 or d['atbstop']
        demand = _clamp((handle-self.brakes[0])/(self.brakes[-1]-self.brakes[0]))
        # Brake pipe and cylinders need time to charge and vent.
        lag = .38 if emergency else 1.45 if self.freight else .55
        air = 1-exp(-dt/lag)
        pressure = 4.5 if emergency else 3.6*max(demand,d['LocoBrake'])
        d['BP'] += ((0 if emergency else 5-1.6*demand)-d['BP'])*air
        d['BrakeCylinder1'] += (pressure-d['BrakeCylinder1'])*air
        compressor = d['Compressor'] > .9 or d['Compressor'] < .1
        d['MR'] = min(9.,max(0.,d['MR'] + (.07*compressor-.005)*dt
                               - .12*max(0,pressure-d['BrakeCylinder1'])*dt))
        rolling = .015 + .045*(3.6*speed/self.vmax)**2
        drive = 0. if d['lock'] else self.accel*d['Throttle']**.76/(1+speed/35)
        braking = (.83 if self.freight else 1.19)*d['BrakeCylinder1']/3.6
        braking += .8*d['DynamicBrake']*min(1,speed/3) + .75*d['hand']
        velocity = max(0., min(self.vmax/3.6, speed+(drive-rolling-braking)*dt))
        d['distance'] += (speed+velocity)*dt/2
        d['speed'] = -velocity if d['Reverser'] < .5 else velocity

    def _emergency(self):
        self._s.update(Throttle=0., TrainBrake=1.)
        self._cancel_fill()

    def _cancel_fill(self):
        for i, (name, _) in list(self._held.items()):
            if name == 'TrainBrake':
                del self._held[i]

    def _safety(self, command):
        d = self._s
        if command in ('release', 'reset'):
            if abs(d['speed']) > .02:
                return 'Sta stil'
            if d['atbstop'] and self.icm and abs(d['TrainBrake']-.8) > .01:
                return 'Rem 7'
            d['atbstop'] = False
            self._unanswered = self._overspeed = 0.
            return 'Vrij'
        if command in ('ack', 'acknowledge'):
            self._unanswered = 0.
            return 'Remmen' if self._overspeed else 'Bevestigd'
        if command == 'toggle':
            command = 'off' if d['ATBFuse'] > .5 else 'on'
        if command in ('on','off'):
            if command == 'off' and abs(d['speed']) > .02:
                return 'Sta stil'
            d['ATBFuse'] = float(command == 'on')
            return 'Aan' if d['ATBFuse'] else 'Uit'
        return 'Demo'

    def _set(self, name, value):
        d = self._s
        if name in _PARKED and abs(d['speed']) > .02:
            return 'Sta stil'
        if self.rotem:
            reason = rotem_practice.interlock(d, name, value, self.brakes[-1])
            if reason:
                return reason
        if name=='BrakeCutIn':
            if name not in d or value not in (0,1):return 'Controleer'
            if d['Throttle']>0:return 'Eerst nul'
            if abs(d['TrainBrake']-self.brakes[-1])>.015:return 'Max. rem'
        if 'VoyagerOff' in d and name in ('MasterKey','Reverser','VoyagerOff'):
            if d['Throttle']>0:return 'Eerst nul'
            if name=='MasterKey':
                if abs(d['TrainBrake']-.75)>.01:return 'Max. rem'
                if not d['VoyagerOff']:return 'Richting'
            else:
                if not d['MasterKey']:return 'Sleutel'
                if abs(d['TrainBrake']-.2)>.01:return 'Min. rem'
                d['VoyagerOff']=name=='VoyagerOff'
                if name=='VoyagerOff':d['Reverser']=.5
        if name == 'TrainBrake':
            if d.get('TubeBrake',0)<-.46 and value<.98:
                if d['TubeBrake']!=-.7777:return 'Opstart'
                if abs(d['speed'])>.02:return 'Sta stil'
            if d['pin']:
                return 'Rempen'
            if d['atbstop'] and value < self.brakes[-1]:
                return 'ATB vrij' if self.icm else 'Ontgrendel'
            if d.get('TubeBrake')==-.7777 and value<.98:d['TubeBrake']=0.
            self._cancel_fill()
            if value >= .98:
                self._emergency()
                return ''
        if name == 'Throttle' and value > d[name] and d['lock']:
            if d['doors'] or d['CabDoorExt']:return 'Deur open'
            if d['Reverser'] == .5:return 'Richting'
            if d['hand'] > .01:return 'Handrem'
            if d['atbstop']:return 'Ingreep'
            if d['LocoBrake'] > .01:return 'Locrem'
            if d['DynamicBrake'] > .01:return 'Dyn. rem'
            if not d.get('BrakeCutIn',1):return 'Remsleutel'
            if d['TrainBrake'] > self.brakes[0] or d['BrakeCylinder1'] > .1:return 'Rem vast'
            if not d['atbcab']:return 'Sleutel'
            return 'Geen stroom'
        if name in ('Reverser','TubeDirection') and d['Throttle'] > 0:
            return 'Eerst nul'
        if name=='Reverser' and 'SteamWheel' in d:
            if d['TrainBrake']<self.brakes[-1]-.01:return 'Max. rem'
            target=round((value-.5)*150,1)
            if not -75<=target<=75:return 'Controleer'
            if d['SteamWheel']*target<0:return 'Eerst nul'
            d['SteamWheel']=target
            value=1 if target>0 else 0 if target<0 else .5
        if name=='TubeDirection':
            d['Reverser']={-.3333:0., .3333:1., .66:1.}.get(value,.5)
        d[name] = value
        if name == 'Headlights':
            self._lights('front' if value > .75 else 'top' if value > .1 else 'donker')
            d[name] = value
        elif name == 'TailLights' and self.icm:
            self._lights('sluit' if value > .5 else 'donker')
        elif name in _LAMPS:
            lamps = tuple(d[key] for key in _LAMPS)
            d['TailLights'] = float(lamps == _LIGHTS['sluit'])
            d['Headlights'] = 1. if lamps == _LIGHTS['front'] else .5 if 1 in lamps else 0.
        return ''

    def _step(self, name, values, delta, wrap=False):
        current = self._s.get(name, 0.)
        if name == 'TrainBrake' and current >= .98:
            return self._set(name,self.brakes[-1]) if delta < 0 else ''
        pos = min(range(len(values)), key=lambda j: abs(values[j]-current)) + delta
        pos = pos % len(values) if wrap else max(0,min(len(values)-1,pos))
        return self._set(name, values[pos])

    def release(self, index):
        self._power_keys.pop(index, None)
        held = self._held.pop(index, None)
        if held:
            name, rest = held
            self._s[name] = rest
            self._update()

    def _hold(self, index, name, down, rest):
        if any(n==name for n,_ in self._held.values()):
            return ''
        if name in ('Pantograph','MCB'):
            return self._set(name,down)
        if name in ('ParkApply','ParkRelease','BrakeTest','Cleaning','Dispatch'):
            if abs(self._s['speed'])>.02:return 'Sta stil'
            if name in ('ParkApply','ParkRelease'):
                parked=name=='ParkApply'
                self._s['hand']=float(parked)
                return 'Vast' if parked else 'Los'
            return {'BrakeTest':'Remproef','Cleaning':'Schoonmaak','Dispatch':'Vertrek'}[name]
        message = self._set(name,down)
        if message:
            return message
        self._held[index] = (name,rest)
        if name == 'BrakeKey':self._s['pin'] = False
        if name == 'ATBRelease':return self._safety('release')
        if name in ('ATBAcknowledge','DeadmanButton'):return self._safety('ack')
        if name in ('HornHigh','HornLow'):return 'Tyfoon'
        if name=='ContactSignaller':return 'Seinpost'
        return ''

    def _key(self, index, key):
        d = self._s
        if key in ('Y','U'):
            if self.freight:return 'Geen deuren'
            if abs(d['speed']) > .02:return 'Sta stil'
            side = 'L' if key == 'Y' else 'R'
            value = 1-d['PassengerDoor_F'+side]
            for end in ('F','B'):
                d['PassengerDoor_'+end+side] = value
            d['Throttle'] = 0.
            return ''
        if key in ('A','D'):
            return self._step('Throttle',self.power,1 if key=='A' else -1)
        if key in ('W','S'):
            return self._step('Reverser',(0,.5,1),1 if key=='W' else -1)
        if key in ("'",';'):
            return self._step('TrainBrake',self.brakes,1 if key=="'" else -1)
        if key == 'BACKSPACE':
            self._emergency()
            return ''
        if key in ('Q','ENTER','DELETE','END','PAGEDOWN','PAGEUP'):
            return self._safety('ack')
        if key == 'CTRL+ENTER':return self._safety('toggle')
        if key in ('H','SHIFT+H','V','SHIFT+V'):
            name,values = ('Headlights',(0,.5,1)) if key.endswith('H') else ('Wipers',(0,1/3,2/3,1))
            return self._step(name,values,-1 if key.startswith('SHIFT') else 1,True)
        if key in ('SPACE','N'):
            return self._hold(index,'HornHigh' if key=='SPACE' else 'HornLow',1,0)
        if key == 'ESC':
            d['paused'] = not d['paused']
            return 'Pauze' if d['paused'] else 'Verder'
        toggles = {'B':'Bell','X':'Sander','I':'GaugeLights','L':'CabLight',
                   'SHIFT+ENTER':'DeadManFuse','CTRL+SHIFT+ENTER':'DeadManFuse',
                   'F1':'HUD','F3':'FPS'}
        if key in toggles or key in ('CTRL+'+str(j) for j in range(1,9)):
            name = toggles.get(key,key)
            d[name] = 1-d.get(name,0.)
            return 'Aan' if d[name] else 'Uit'
        if key in ('0','1','2','3','5','8','9','CTRL+0','CTRL+-','CTRL+=',
                   'CTRL+LEFT','CTRL+RIGHT','LEFT','RIGHT'):
            d['camera'] = key
            return 'Kaart' if key=='9' else 'Camera'
        return {'CTRL+G':'Seinpost','C':'Conducteur','T':'Dienst','TAB':'Menu',
                'SHIFT+SPACE':'Foto'}.get(key,'Demo')

    def press(self, index, action_tuple):
        if not action_tuple:
            return ''
        op,*args = action_tuple
        d = self._s
        result = ''
        if self.profile.get('combined') and op=='step' and args[0]=='Throttle' and args[2]>0:
            if not self._power_keys.setdefault(index, True):
                return ''
        if self.rotem and (action_tuple == rotem_practice.RESTART or
                           (args and args[0] in rotem_practice.CONTACTS)):
            result = rotem_practice.press(d, action_tuple, self.brakes[-1])
        elif op == 'set':result = self._set(*args[:2])
        elif op == 'step':result = self._step(*args)
        elif op == 'hold':result = self._hold(index,*args)
        elif op == 'key':result = self._key(index,args[0].upper())
        elif op == 'lights':self._lights(args[0])
        elif op == 'night':
            d.update(CabLight=0.,TrainLights=1.,GaugeLights=1.,
                     GaugeLightDimmer=.3, IndicatorBrightness=1.)
        elif op == 'enable_atb':result = self._safety('on')
        elif op == 'safety':result = self._safety(args[0])
        elif op == 'brake_release':result = self._set('TrainBrake',self.brakes[0])
        elif op in ('voyager_min','voyager_max') and 'VoyagerOff' in d:
            if abs(d['speed'])>.02:return 'Sta stil'
            if d['Throttle']>0:return 'Eerst nul'
            if op=='voyager_min' and not d['MasterKey']:return 'Sleutel'
            result=self._set('TrainBrake',-args[1])
        elif op == 'tube_brake' and 'TubeBrake' in d:
            if abs(d['speed'])>.02:return 'Sta stil'
            if args[1]!=-1 and not d['TubeDeadman']:return 'Dodeman'
            d.update(TubeBrake=args[1],TrainBrake=self.brakes[-1],Throttle=0.)
            if args[1]==-.7777:self._emergency()
        elif op == 'emergency':self._emergency()
        elif op == 'setup':
            if abs(d['speed']) > .02:return 'Sta stil'
            self._ready()
            result = 'Rijklaar'
        elif op == 'up':self.release(index)
        elif op == 'disconnect':
            for i in list(self._held):self.release(i)
        elif op == 'launch':result = 'Demo'
        self._update()
        return result
