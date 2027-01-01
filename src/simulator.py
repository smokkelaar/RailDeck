"""TSW7 on localhost. Subscribe to the current cab, never to a stored vehicle ID."""
import concurrent.futures as cf
import ctypes
import http.client
import json
import logging
import math
import random
import os
from pathlib import Path
import threading
import time
from urllib.parse import quote,unquote
from profiles import identify, UNKNOWN
from discover import discover, CAB_PATHS, cab_from_values, get_active_cab, driver_cab, shunter_desk, endpoint_writable, canonical_nodes
import handles
import precision
import lamps
import protection
import signals_cab
import doors

ACTOR = 'CurrentDrivableActor'
SLASH_CONTROLS=('ATB/ERTMS_CutOut','Head/MarkerLights','AWS/TPWS_Reset')

def pressure_fields(actor,listing=None):
    """Keep the original units when a vehicle uses different air system nodes."""
    nodes=dict(BP='BP',MR='MR',BrakeCylinder1='BrakeCylinder1')
    if actor in ('RVM_SBN_OBB_4024_T1_C','RVM_SBN_OBB_4024_T2_C'):
        nodes['BrakeCylinder1']='BrakeCylinder_11'
    if actor in ('RVM_DLG_DB_766pbzfa_C','RVM_DLG_DB_BR143_C'):
        nodes.update(BP='AirPipe (BP)',MR='MainRes',BrakeCylinder1='BrakeCylinder')
    elif actor=='RVM_DLG_DB_BR294_C':
        nodes.update(BP='AirPipe (BP)',MR='MainReservoir',BrakeCylinder1='BrakeCylinder')
    elif actor=='RVM_MKN_DB_BR111_C':
        nodes.update(BP='HL',MR='HLB')
    elif (isinstance(listing,dict) and listing.get('NodePath')==ACTOR+'/Simulation'
            and listing.get('NodeName')=='Simulation' and isinstance(listing.get('Nodes'),list)):
        # Only exact pneumatic nodes. A brake demand, local control pressure
        # or equalising reservoir is not a reading from the train pipe.
        found={n.get('Name') for n in listing['Nodes']
               if isinstance(n,dict) and isinstance(n.get('Name'),str)}
        for role,choices in (
                ('BP',('BrakePipe','AirPipe (BP)','BP (AirPipe)')),
                ('MR',('MainRes','MainReservoir','AirPipe (MR)','MR (AirPipe)')),
                ('BrakeCylinder1',('BrakeCylinder','BrakeCylinder_1','BrakeCylinder_11','BrakeCylinder_1_1'))):
            if nodes[role] not in found:
                nodes[role]=next((n for n in choices if n in found),nodes[role])
    return {role:(ACTOR+'/Simulation/'+node+'.Pressure_BAR_G','Pressure_BAR_G')
            for role,node in nodes.items()}

def api_path(path):
    # TSW uses / between nodes but also accepts escaped / in a node's name.
    result=quote(path,safe='/.')
    for node in SLASH_CONTROLS:
        if '/'+node+'.' in result:
            return result.replace('/'+node+'.','/'+quote(node,safe='')+'.')
    return result

SNG={
    'ATBFuse':('ATB/ERTMS_CutOut',(0,1)),
    'MasterKey':('MasterKey',(0,1)),
    'Reverser':('Reverser',(0,.5,1)),
    'Wipers':('WiperSpeed',(0,.333,.666,1)),
    'HornHigh':('HornHigh',(1,0)),
    'HornLow':('HornLow',(1,0)),
    'DeadManFuse':('Deadman',(0,1)),
    'SNGInterval':('WiperIntervalSpeed',tuple(i/9 for i in range(10))),
    'BlindLeft':('Blind_L',(0,.25,.5,.75,1)),
    'BlindFront':('Blind_M',(0,.25,.5,.75,1)),
    'BlindRight':('Blind_R',(0,.25,.5,.75,1)),
    'ParkApply':('ParkingBrakeApply',(1,0)),
    'ParkRelease':('ParkingBrakeRelease',(1,0)),
    'BrakeTest':('BrakeTest',(1,0)),
    'Cleaning':('CleaningSignal',(1,0)),
    'Dispatch':('DepartureDispatch',(1,0)),
}
BRAKE = (0,.2,.3,.4,.467,.534,.601,.668,.735,.8,1)
POWER = tuple(i/11 for i in range(12))
POWER_TEXT = '0 R S SZ1 SZ2 SZ3 P PZ1 PZ2 PZ3 PZ4 PZ5'.split()
BRAKE_TEXT = 'Uit Vullen Los 1 2 3 4 5 6 7 Nood'.split()
WIPER = ('Uit','Interval','Langzaam','Snel')
THIRDS = (0,1/3,2/3,1)
HALVES = (0,.5,1)
BINARY = (0,1)
INTERVAL = (0,.2,.4,.6,.8,1)
BRIGHT = tuple(i/10 for i in range(11))
LAMPS = ('HeadLightLeft','HeadLightCenter','HeadLightRight')
LIGHTS = {'front':(1,1,1),'sluit':(0,0,0),'donker':(.5,0,.5),'top':(.5,1,.5)}
CONTROLS = """Throttle TrainBrake Reverser MasterKey MainModeSelector
HeadLightLeft HeadLightCenter HeadLightRight TrainLights CabLight CabLightDoor
GaugeLights GaugeLightDimmer IndicatorBrightness Wipers WiperIntervalTime
Compressor EPBrakeSwitch TrainVoltageSupply TrainHeating ATBFuse DeadManFuse
PantographSelector PantographCompressor Lijnstoom UncoupleValve
BlindLeft BlindFront BlindRight BlindTop CabDoorInt CabDoorExt
SecondmanSeat PassengerDoor_FL PassengerDoor_FR PassengerDoor_BL PassengerDoor_BR""".split()
EXTRA = {
    'class': (ACTOR+'.ObjectClass','ObjectClass'),
    'vehicle': (ACTOR+'.VehicleID','VehicleID'),
    'speed':(ACTOR+'.Function.HUD_GetSpeed','Speed (ms)'),
    'atbspeed':(ACTOR+'/ATB_ServiceV1.Property.CurrentSpeed_ms','Value'),
    'limit':('DriverAid.Data',None),
    'pin':(ACTOR+'.Property.BrakeLeverLockState','Value'),
    'lit':(ACTOR+'.Property.TrainLightsState','Value'),
    'lock':(ACTOR+'.Function.HUD_GetIsTractionLocked','IsTractionLocked'),
    'amps':(ACTOR+'.Function.HUD_GetAmmeter','Amps'),
    'volts':(ACTOR+'/Simulation/CurrentCollector.OutVoltage_V','OutVoltage_V'),
    'hand':(ACTOR+'/Simulation/Handbrake.ApplicationValue','ApplicationValue'),
    'atb':(ACTOR+'/ATB_ServiceV1.Function.ATB_GetMaxPermittedSpeed',None),
    'atbhud':(ACTOR+'/ATB_ServiceV1.Property.HUD_MaxSpeed','Value'),
    'atbrun':(ACTOR+'/ATB_ServiceV1.Property.bActiveRunning','Value'),
    'atbcut':(ACTOR+'/ATB_ServiceV1.Property.bCutIn','Value'),
    'atbcab':(ACTOR+'/ATB_ServiceV1.Property.bCabEngaged','Value'),
    'atbon':(ACTOR+'/ATB_ServiceV1.Property.bEnabled','Value'),
    'atbstop':(ACTOR+'/ATB_ServiceV1.Function.ATB_GetEmergencyBrake','bEmergency'),
    'alerter':(ACTOR+'.Function.HUD_GetAlerter',None),
    **{k:(ACTOR+'/Simulation/'+k+'.Pressure_BAR_G','Pressure_BAR_G') for k in ('BP','MR','BrakeCylinder1')}
}
FIELDS = {**EXTRA,**{n:(ACTOR+'/'+n+'.InputValue','InputValue') for n in CONTROLS}}
BY_PATH = {path:(n,k) for n,(path,k) in FIELDS.items()}
FAST = ('class','vehicle','speed','atbspeed','Throttle','TrainBrake','Reverser','pin',
        'ATBFuse','atbrun','atbcut','atbcab','atbon','atb','atbhud','atbstop','alerter')
STARTUP_FIELDS = frozenset(('EmergencyValve','TrainBrake','CombinedHandle','Throttle','TapChanger',
    'BrakeRocker','Reverser','MasterKey','BrakeCutIn','CabEnable','CabActive','BrakeHandle',
    'BrakeValve','ArrowHandle','ArrowPlug','LocoBrake','PBC294','Valve363','Power363','Reverser363',
    'Panel363','Loco363',*handles.TUBE_SWITCHES))
SLOW = tuple(n for n in FIELDS if n not in FAST)

def decode(entries,by_path=BY_PATH):
    data={}
    for entry in entries:
        path=unquote(entry.get('Path') or '')
        if not entry.get('NodeValid') or path not in by_path:continue
        field,key=by_path[path]
        values=entry.get('Values') or {}
        if field=='speed':
            for label in ('Speed (ms)','Speed (m/s)','Speed'):
                val=values.get(label)
                if type(val) in (float,int) and math.isfinite(val) and abs(val)<150:
                    data['speed']=val
                    break
        elif key is None and isinstance(values,dict):data[field]=values
        elif key in values and values[key] is not None:data[field]=values[key]
    # ATB may be isolated. Only use its reading while the system is operating.
    fallback=data.get('atbspeed')
    if ('speed' not in data and data.get('atbrun') and type(fallback) in (float,int)
            and math.isfinite(fallback) and abs(fallback)<150):
        data['speed']=fallback
    return data

def closest(val, steps):
    return min(range(len(steps)),key=lambda i:abs(steps[i]-val))

def same_detent(actual, requested, steps):
    """A nearby position can still belong to a different notch."""
    if not isinstance(actual,(float,int)) or not math.isfinite(actual):
        return False
    if abs(actual-requested)>=.025:
        return False
    return all(abs(actual-requested)<abs(actual-v) for v in steps if v!=requested)

def key_path():
    buf=ctypes.create_unicode_buffer(32768)
    if ctypes.windll.shell32.SHGetFolderPathW(None,5,None,0,buf):
        raise OSError('Map Documenten ontbreekt')
    return Path(buf.value)/'My Games'/'TrainSimWorld7'/'Saved'/'Config'/'CommAPIKey.txt'

class SimError(Exception):
    pass

class Sim:
    def __init__(self):
        self.filename=key_path()
        self.token=''
        self.snapshot={}
        self.last=0
        self.online=False
        self.status='Offline'
        self.stop=threading.Event()
        self.reads=threading.local()
        self.query='?Subscription='+str(7000000+random.randrange(900000))
        self.details='?Subscription='+str(8000000+int(self.query.split('=')[1])%1000000)
        self.detail_at=0
        self.slow_sample=0
        self.dirty=threading.Event()
        self.wake=threading.Event()
        self.registered=set()
        self.detail_page=False
        self.frame=0
        self.failures=0
        self.last_log=0
        self.subscribed=False
        self.watching=None

        self.sequence=0
        self.reset_cab()

    def reset_cab(self):
        self.snapshot={}
        self.identity=None
        self.profile=UNKNOWN
        self.nodes={}
        self.handles={}
        self.special={}
        self.lamps={}
        self.fields=dict(FIELDS)
        self.fast,self.slow=FAST,SLOW
        self.paths=BY_PATH
        self.confirmed=set()
        self.pending_checks=[]
        self.transient={}
        self.springs=set()
        self.cab_node=''
        self.next_cab_check=0
        self.next_detail_job=0
        self.slow_sample=0
        self.detail_at=0

    def request(self, route, verb='GET', timeout=1.2):
        for attempt in range(3):
            try:
                return self._request(route,verb,timeout)
            except SimError as exc:
                if attempt>=2 or verb=='PATCH' or str(exc) not in {
                    'ConnectionAbortedError','RemoteDisconnected','ConnectionResetError',
                    'IncompleteRead','JSONDecodeError'}:raise
                time.sleep(.035*(attempt+1))

    def _drop_read(self):
        old=getattr(self.reads,'idle',None)
        if old:
            self.reads.idle=None
            old[0].close()

    def _request(self,route,verb,timeout):
        # TSW will close idle HTTP connections, sometimes within a single frame.
        # A series of reads in one worker and cab may end with one command.
        # Never retain a connection after a write, failed read or cab change.
        keep=(verb=='GET' and route.startswith(('get/','list/','subscription?'))
              and not self.stop.is_set())
        old=getattr(self.reads,'idle',None)
        self.reads.idle=None
        identity=self.identity
        c=None
        if old:
            prior,stamp,cab=old
            age=time.monotonic()-stamp
            final_write=(verb=='PATCH' and route.startswith('set/'+ACTOR+'/')
                         and ('.InputValue?Value=' in route or '.Interacting?Value=' in route)
                         and identity is not None
                         and self.snapshot.get('_id')==identity and not self.stop.is_set())
            if (keep or final_write) and 0<=age<.008 and cab==identity and prior.sock is not None:
                c=prior
            else:
                prior.close()
        # Direct loopback, no system proxy or redirects. Never log the game key.
        try:
            if c is None:
                c=http.client.HTTPConnection('127.0.0.1',31270,timeout=timeout)
            else:
                c.timeout=timeout
                c.sock.settimeout(timeout)
            headers={'DTGCommKey':self.token,'Connection':'keep-alive' if keep else 'close'}
            c.request(verb,'/'+route,headers=headers)
            resp=c.getresponse()
            body=resp.read()
            received=time.monotonic()
            data=json.loads(body)
            if resp.status!=200 or data.get('Result')=='Error':
                raise SimError(data.get('errorCode') or data.get('Message','TSW antwoordt niet'))
            if (keep and not resp.will_close and c.sock is not None
                    and self.identity==identity and not self.stop.is_set()):
                self.reads.idle=(c,received,identity)
                c=None
            return data
        except (ValueError,OSError,http.client.HTTPException) as e:
            raise SimError(type(e).__name__) from None
        finally:
            if c is not None:c.close()

    def connect(self):
        self.token=self.filename.read_text(encoding='utf-8-sig').strip()
        meta=self.request('info')['Meta']
        if not str(meta['GameName']).startswith('Train Sim World 7'):
            raise SimError('Andere versie')
        self.online=True

    def read(self,field,timeout=.55):
        path,k=self.fields.get(field,(ACTOR+'/'+self.nodes.get(field,field)+'.InputValue','InputValue'))
        v=self.request('get/'+api_path(path),timeout=timeout)['Values']
        if field=='speed':
            return decode([dict(NodeValid=True,Path=path,Values=v)]).get('speed')
        return v[k] if k else v

    def changed(self,details=False):
        if details:self.dirty.set()
        self.wake.set()

    def settle_power(self):
        """Release the CTC-5 selector after power. A jump to idle leaves it
        locked. Input .02 stays in the idle notch, so no power is requested."""
        identity=self.identity
        if (not identity or self.snapshot.get('_id')!=identity or self.profile['short']!='CTC-5'
                or 'Throttle' not in self.confirmed or self.read('Throttle')!=0):
            raise SimError('Geen nulstand')
        node=quote(self.nodes.get('Throttle','Throttle'),safe='')
        try:
            self.request(f'set/{ACTOR}/{node}.InputValue?Value=0.0200000','PATCH',.40)
            time.sleep(.12)
        finally:
            if self.identity==identity:self.set('Throttle',0.)

    def set(self,name,value,prop='InputValue'):
        identity=self.identity
        if not identity or self.snapshot.get('_id')!=identity:
            raise SimError("Geen actieve cabine")
        if not self.profile['icm']:
            allow_hold=prop=='Interacting' and name in self.springs
            if name not in self.confirmed or not (allow_hold or prop=='InputValue'):
                raise SimError("Schakelaar ontbreekt")
            if (value not in (0,1) if allow_hold else value not in self.options(name)):
                raise SimError("Ongeldige stand")
        elif not 0<=value<=1:
            raise ValueError('ongeldige stand')
        logical=name
        name=quote(self.nodes.get(name,name),safe='')
        route=(f'set/{ACTOR}/{name}.{prop}?Value={value:.7f}' if prop=='InputValue'
               else f'set/{ACTOR}/{name}.{prop}?Value={int(value)}')
        try:
            for attempt in range(3):
                try:
                    self.request(route,'PATCH',.40)
                    return
                except SimError as exc:
                    if str(exc) not in {'ConnectionAbortedError','RemoteDisconnected','ConnectionResetError',
                                        'IncompleteRead','JSONDecodeError','TimeoutError'}:raise
                    # The simulator may apply even the retry and then drop the response.
                    # Do not repeat a successful write or send it into a different cab.
                    if not self.valid() or self.identity!=identity:raise
                    time.sleep(.04*(attempt+1))
                    if prop=='InputValue':
                        steps=() if self.profile['icm'] else self.options(logical)
                        actual=self.read(logical,.28)
                        if self.identity!=identity or self.snapshot.get('_id')!=identity:raise
                        limit=handles.service_end(self.profile,self.snapshot,logical)
                        if limit is not None and (type(actual) not in (int,float) or not math.isfinite(actual)
                                or handles.beyond_service(logical,limit,actual)):raise
                        if logical=='TrainBrake' and self.profile['short']=='BR 111' and value==.105:
                            # The 111 reports Running (.1) even after a successful
                            # alignment. Never retry against a newly applied brake.
                            if not same_detent(actual,.1,steps):raise
                            demand=self.read('ValveDemand',.28)
                            if type(demand) not in (int,float) or not 0<=demand<=.81:raise
                            if demand<.01:return
                            if demand<.19:raise
                        elif same_detent(actual,value,steps):return
                        elif logical=='Throttle' and handles.guarded_power(identity[1]):
                            # A new reading could be on the other side of idle.
                            # Re-evaluate the live range on the next key press.
                            raise
                    else:
                        current=self.request('get/'+ACTOR+'/'+name+'.Interacting',timeout=.4)['Values']
                        if current.get('Interacting')==bool(value):return
                    if (attempt>=2 or self.read('vehicle',.28)!=identity[2] or self.read('class',.28)!=identity[1]
                            or self.identity!=identity or not self.valid()):raise
        finally:
            # Request feedback only after the write. Events coalesce when
            # several lamps change at once, without an extra polling thread.
            self.changed(details=logical not in self.fast)

    def group(self,items):
        if len(items)==1:
            self.set(*items[0])
            return
        with cf.ThreadPoolExecutor(4) as pool:
            list(pool.map(lambda p:self.set(*p),items))

    def again(self,key,exc):
        if str(exc) not in {'ConnectionAbortedError','RemoteDisconnected','ConnectionResetError',
                            'IncompleteRead','JSONDecodeError','TimeoutError'}:return False
        self.transient[key]=self.transient.get(key,0)+1
        return self.transient[key]<=2

    def register(self,names,query):
        def add(name):
            if self.stop.is_set(): return
            path=api_path(self.fields[name][0])
            try:self.request('subscription/'+path+query,'POST',.8)
            except SimError as exc:
                if name in ('class','vehicle','speed'):raise
                if self.again(name,exc):return
                # Unsupported optional channels should not interrupt speed samples.
            self.registered.add(name)
        missing=[n for n in names if n not in self.registered]
        if missing:
            with cf.ThreadPoolExecutor(2) as pool:list(pool.map(add,missing))

    def subscribe(self):
        self.subscribed=True
        self.register(self.fast,self.query)

    def refresh(self,details=False):
        result=self.request('subscription'+(self.details if details else self.query),timeout=.85)
        if 'Entries' not in result:raise SimError('NoSuchSubscription')
        return decode(result['Entries'],self.paths)

    def unsubscribe(self):
        self._drop_read()
        if self.subscribed:
            for query in (self.query,self.details):
                try:self.request('subscription'+query,'DELETE',.45)
                except SimError:pass
        self.subscribed=False
        self.registered.clear()
        self.detail_at=0

    def valid(self):
        return bool(self.snapshot.get('_id')) and time.monotonic()-self.last<1.35

    def options(self,name):
        if name in self.special:return self.special[name][1]
        if name in ('Throttle','CombinedHandle') and name in self.handles:
            normal=self.handles[name][1]
            train=self.profile['short']
            if train in precision.CONTINUOUS:
                levels=precision.inputs(train,name,normal,handles.neutral(self.snapshot.get('class')))
                if levels:return normal+levels
        if name=='Throttle' and name in self.handles:
            normal=self.handles[name][1]
            return normal+handles.shared_brake(self.snapshot)[1:]
        if name=='TrainBrake' and name in self.handles:
            if self.profile['short']=='BR 111':
                # The valve can lag the lever by one change. The small
                # movement inside Running snaps back to .1 in this cab.
                return self.handles[name][1]+(.105,)
            if self.profile['short'] in handles.LAP_BRAKES:return self.handles[name][1]+(.8,)
            return self.handles[name][1]+handles.VALVE_STOPS.get(self.profile['short'],())
        if name=='CombinedHandle' and name in self.handles and self.profile['short']=='LU 1972':
            return handles.TUBE_BRAKES[:-1]+self.handles[name][1]
        if name in self.handles:return self.handles[name][1]
        if name in self.lamps:
            values=self.lamps[name][1]
            return (0,.5,1) if len(values)==1 else values
        return ()

    def prepare(self,actor,vehicle):
        self.reset_cab()
        self.sequence+=1
        self.profile=p=identify(actor)
        side=''
        if not p['icm']:
            if p['short'] in ('153 PRM','153 Lite'):
                side,self.cab_node=driver_cab(self.request,self.stop.is_set,include_node=True)
                if side not in ('L','S'):side,self.cab_node='',''
            elif p['short'] in ('BR 294','BR 363'):
                side,self.cab_node=shunter_desk(self.request,actor,self.stop.is_set)
            else:
                side,self.cab_node=get_active_cab(self.request,self.stop.is_set,include_node=True)
            self.next_cab_check=time.monotonic()+3
            children=canonical_nodes(self.request,self.stop.is_set) if p is not UNKNOWN else {}
            found=discover(self.request,self.stop.is_set,side,children=children)
            self.handles=handles.for_cab(actor,side) if p is not UNKNOWN else {}
            self.lamps=lamps.for_cab(actor,side) if p is not UNKNOWN else {}
            if p['short']=='SNG 3':self.special=dict(SNG)
            elif p is not UNKNOWN:
                self.special={**protection.for_cab(actor,side),**signals_cab.for_cab(actor,side)}
                self.special.update(handles.direction_controls(p['short'],side,actor))
            monitored=('Reverser','MasterKey','Wipers','CabLight','TrainLights',
                       'GaugeLights','InstrumentLights','Headlights','TailLights',
                       'Pantograph','MCB','DynamicBrake','LocoBrake','Sander')
            self.nodes={k:found[k] for k in monitored if k in found}
            if p['short']=='SNG 3':
                for end in ('FL','BL','FR','BR'):
                    self.nodes['PassengerDoor_'+end]='PassengerDoor_'+end
            for k,(node,steps) in {**self.handles,**self.lamps,**self.special}.items():
                if (any(c in node for c in '/.?#%') and node not in SLASH_CONTROLS) or not steps:continue
                self.nodes[k]=children.get(node.casefold(),node)
                self.pending_checks.append(k)
            self.fields={k:FIELDS[k] for k in ('class','vehicle','speed','limit','lock',
                           'amps','volts','alerter','BP','MR','BrakeCylinder1','hand')}
            self.fields.update(cab=(CAB_PATHS[0],None),cab2=(CAB_PATHS[1],None))
            if self.cab_node:self.fields['at_desk']=('DriverInput/'+self.cab_node+'.InputValue','InputValue')
            # Prefer the exact calibrated lever over a discovery alias.
            self.fields.update({k:(ACTOR+'/'+node+'.InputValue','InputValue')
                                for k,node in self.nodes.items()})
            listing=None
            if p is not UNKNOWN:
                try:listing=self.request('list/'+ACTOR+'/Simulation',timeout=.45)
                except SimError:pass
            self.fields.update(pressure_fields(actor,listing))
            if actor=='RVM_MKN_DB_BR111_C':
                self.fields['ValveDemand']=(ACTOR+'/Simulation/ForceRunDown_1.TrainBrake','TrainBrake')
            elif p['short'] in doors.TRAINS:
                self.fields.update(doors.feedback(p['short'],side,ACTOR))
            elif p['short']=='BR 363' and side in ('L','R'):
                self.fields['Direction363']=(ACTOR+'.Function.HUD_GetDirection',None)
                self.fields['Desk363']=(ACTOR+'/Changeover_'+side+'.Function.IsSet','ReturnValue')
            elif actor=='RVM_DLG_DB_BR294_C' and side in ('L','R'):
                self.fields['Desk294']=(ACTOR+'.Function.GetActiveControlStand',None)
                self.fields['BrakeMode294']=(ACTOR+'.Function.GetBrakeSelection','State')
                self.fields['Direction294']=(ACTOR+'.Function.HUD_GetDirection',None)
                self.fields['Engine294']=(ACTOR+'.Function.GetIsEngineRunning','ReturnValue')
            if p['short']=='ÖBB 4024':
                self.fields['CabActive']=(ACTOR+'.Function.HUD_GetDirection','IsActive')
            if p['short']=='8F TTC':
                self.fields['SteamWheel']=(ACTOR+'/Reverser.Function.GetCurrentOutputValue','ReturnValue')
                self.fields['SteamBrakeInput']=(ACTOR+'/SteamBrake.InputValue','InputValue')
                self.fields['SteamEnabled']=(ACTOR+'/Reverser_RailDriver.Property.bInputEnabled','Value')
            if p['short']=='HSP46':
                self.fields['DirectionEnabled']=(ACTOR+'/ReverserLever.Property.bInputEnabled','Value')
            elif p['short'] in ('Rotem','Palm Cloud','GP38-2'):
                self.fields['DirectionEnabled']=(ACTOR+'/Reverser.Property.bInputEnabled','Value')
            if p['short']=='ALP-46' and side in ('F','B'):
                self.fields['PowerNotch']=(ACTOR+'/PowerHandle_'+side+'.Function.GetCurrentOutputValue','ReturnValue')
            elif p['short'] in ('ALP-45DP','NJT ML'):
                self.fields['PowerNotch']=(ACTOR+'/MasterController.Function.GetCurrentOutputValue','ReturnValue')
            elif p['short']=='AC4400':
                self.fields['PowerNotch']=(ACTOR+'/ThrottleAndBrake.Function.GetCurrentOutputValue','ReturnValue')
            if p['short'] in ('SD40-2','SD40 TTC'):
                # Read only on a deliberate start-up action, not every frame.
                for role,(node,_) in protection.freight_valves(p['short']).items():
                    self.fields[role+'Max']=(ACTOR+'/'+node+'.Function.GetMaximumInputValue','ReturnValue')
            if 'Bell' in self.special:
                # The input can return to rest while the exterior bell keeps ringing.
                self.fields['BellState']=(ACTOR+'/'+self.special['Bell'][0]+'.Function.GetCurrentOutputValue','ReturnValue')
                self.fields['BellPressed']=(ACTOR+'/'+self.special['Bell'][0]+'.Interacting','Interacting')
            if actor=='RVM_TTC_Doppelstock_766pbzfa_C':
                # All five pushbuttons spring back. Read the selected mode separately.
                self.fields['CoachLights']=(ACTOR+'.Function.GetPassengerLighting',None)
            if p['short'] in ('CTC-5','NJT ML'):
                self.fields['BrakeOut']=(ACTOR+'/BrakeCut-OutProxy.InputValue','InputValue')
            elif p['short']=='ALP-45DP':
                self.fields['BrakeOut']=(ACTOR+'.Property.CurrentBrakeMode','Value')
            elif p['short']=='ALP-46' and side in ('F','B'):
                self.fields['BrakeOut']=(ACTOR+'.Property.AutomaticBrake_'+side+'_Mode','Value')
            if 'ParkApply' in self.special and p['short']!='66 TTC':
                # The BR 185.2 can report IsApplied even with its valve in
                # release and no force. Use the actual spring brake feedback.
                self.fields.pop('hand',None)
                self.fields.update(
                    parkValve=(ACTOR+'/Simulation/ParkingBrakeApplication.ValvePosition','ValvePosition'),
                    parkForce=(ACTOR+'/Simulation/ParkingBrakeCylinder.PistonForce','PistonForce'))
            if p['region']=='NL':
                if p['short']=='SNG 3':
                    from pis import FIELDS as display_fields
                    self.fields.update(display_fields)
                for k in ('atbspeed','atbhud','atbrun','atbstop','atbcut','atbcab','atbon','atb'):
                    path,field=FIELDS[k]
                    self.fields[k]=(path.replace('/ATB_ServiceV1.','/ATB_Service.'),field)
            self.paths={path:(k,field) for k,(path,field) in self.fields.items()}
            self.fields={k:t for k,t in self.fields.items() if self.paths[t[0]][0]==k}
            quick_brakes=('hand','BrakeRocker','BP','BrakeCylinder1') if p['short']=='66 TTC' else ()
            self.fast=tuple(k for k in self.fields if k in FAST or k in
                            ('cab','cab2','CombinedHandle','at_desk','LocoBrake','ValveDemand',*quick_brakes))
            # Check the driving desk before optional lights when changing trains.
            self.pending_checks.sort(key=lambda name:name not in STARTUP_FIELDS)
            self.slow=tuple(sorted((k for k in self.fields if k not in self.fast),
                                   key=lambda name:name not in STARTUP_FIELDS))
        self.identity=(self.sequence,actor,vehicle,side)
        logging.info('Profiel %s, cabine %s',p['short'],side or '-')

    def check_next(self):
        # Only from the finite calibration tables. Never probe arbitrary nodes.
        k=self.pending_checks[0]
        node=self.nodes[k]
        try:
            meta=self.request('list/'+ACTOR+'/'+quote(node,safe=''),timeout=.46)
            if endpoint_writable(meta,node):
                self.confirmed.add(k)
                if ((k in self.lamps and len(self.lamps[k][1])==1)
                        or k in ('PZBAck','PZBRelease','PZBOverride','AWSAck','AlertAck',
                                 'HornHigh','HornLow','SequenceHorn','Buzzer','ParkApply','ParkRelease','Start294','PBC294',
                                 'Power363','Reverser363','Panel363','Loco363',
                                 *doors.BUTTONS,'Sander','USCutInButton','Bell','BrakeRocker',
                                 'BrakeTest','Cleaning','Dispatch','PantoSwitch')) and endpoint_writable(meta,node,'Interacting'):
                    self.springs.add(k)
        except SimError as exc:
            if self.again('check:'+k,exc):self.pending_checks.append(k)
        except (ValueError,TypeError,AttributeError):pass
        finally:
            # A request in flight is still pending. Consumers must never see
            # an empty queue while the final check waits for a response.
            self.pending_checks.pop(0)

    def _poll(self):
        if not self.online:self.connect()
        if not self.subscribed:
            try:actor=self.read('class',.75)
            except SimError as exc:
                if not any(w in str(exc).lower() for w in ('not found','valid data','nosuch','notfound','invalidnode')):raise
                actor=''
            if not actor:
                self.failures=0
                self.status='Kies rit'
                return 1.
            self.status='Koppelen'
            vehicle=self.read('vehicle',.75)
            if vehicle is None or vehicle=='':return .65
            self.prepare(actor,vehicle)
        self.subscribe()
        frame_started=time.monotonic()
        data=self.refresh()
        seq,actor,vehicle,side=self.identity
        cab=cab_from_values(data.get('cab')) or cab_from_values(data.get('cab2'))
        # A Class 153 has a large and a small driving desk, not a reliable
        # front/back mapping. Use only its live DriverInput controls.
        tfw=self.profile['short'] in ('153 PRM','153 Lite')
        shunter=self.profile['short'] in ('BR 294','BR 363')
        if tfw or shunter:cab=''
        # A desk can be occupied with its key out. DriverInput only exposes
        # that desk, while CurrentDrivableActor may expose both ends.
        seat_lost=False
        if self.cab_node:
            seat_lost='at_desk' not in data
        elif side and not cab:
            seat_lost=True
        elif not side and not cab and not self.profile['icm'] and time.monotonic()>=self.next_cab_check:
            self.next_cab_check=time.monotonic()+5
            if tfw:
                found=driver_cab(self.request,self.stop.is_set)
                if found in ('L','S'):cab=found
            elif shunter:
                cab,_=shunter_desk(self.request,actor,self.stop.is_set)
            elif any(k.endswith(('_F','_B')) for k in self.nodes.values()) or not self.lamps:
                cab=get_active_cab(self.request,self.stop.is_set)
        if (data.get('class')!=actor or data.get('vehicle')!=vehicle
                or seat_lost or (cab and cab!=side) or (self.profile['icm'] and 'TrainBrake' not in data)):
            self.reset_cab()
            self.unsubscribe()
            self.status='Koppelen'
            return .22
        data['_id']=self.identity
        data['_profile']=self.profile
        data['_handles']={n:t[1] for n,t in self.handles.items() if n in self.confirmed and n in data}
        data['_lamps']={n:t[1] for n,t in self.lamps.items() if n in self.confirmed}
        data['_nodes']=self.nodes
        data['_special']={k:t[1] for k,t in self.special.items() if k in self.confirmed}
        self.snapshot={**{k:self.snapshot[k] for k in self.slow if k in self.snapshot},**data}
        self.last=time.monotonic()
        self.frame+=1
        self.status=self.profile['short']
        self.failures=0
        missing=[n for n in self.slow if n not in self.registered]
        try:
            # Keep priority for speed and cab identity. If a slow request
            # used the available time, resume with the next job on the next
            # frame. One repeatedly slow endpoint cannot starve the others.
            for _ in range(3):
                if self.stop.is_set() or time.monotonic()-self.last>=.35:break
                job=self.next_detail_job
                self.next_detail_job=(job+1)%3
                if job==0:
                    if self.pending_checks:self.check_next()
                    if self.pending_checks and time.monotonic()-self.last<.08:
                        self.check_next()
                    continue
                if job==1:
                    if missing:self.register(missing[:2],self.details)
                    if len(missing)>2 and time.monotonic()-self.last<.18:
                        self.register(missing[2:4],self.details)
                    continue
                if any(n not in self.registered for n in missing):continue
                if not self.dirty.is_set() and self.last<self.detail_at:continue
                self.dirty.clear()
                started=time.monotonic()
                extra=self.refresh(True)
                # A dropped registration can still return a successful POST.
                # Retry confirmed controls only, bounded even for dead nodes.
                for field in self.slow:
                    if field in self.confirmed and field not in extra:
                        if self.again('feedback:'+field,'TimeoutError'):self.registered.discard(field)
                self.snapshot={**extra,**data}
                self.slow_sample=started
                self.detail_at=time.monotonic()+(.55 if self.detail_page else 1.25)
        except SimError as exc:
            if 'nosuchsubscription' in str(exc).lower():
                self.registered.difference_update(self.slow)
            self.detail_at=time.monotonic()+1.3
        if not self.profile['icm'] and self.nodes:
            # One subscription value may represent both ends of a sprung switch.
            aliases={}
            for k,node in self.nodes.items():
                source=self.paths.get(ACTOR+'/'+node+'.InputValue',(None,))[0]
                if source!=k and source in self.snapshot:aliases[k]=self.snapshot[source]
            if aliases:self.snapshot={**self.snapshot,**aliases}
        if missing or self.pending_checks:return .08
        interval=.15 if abs(data.get('speed',0))>.12 else .28
        # Include the time spent waiting for TSW's speed response. Slow
        # replies still leave a minimum gap before requesting another frame.
        return max(.06,interval-(time.monotonic()-frame_started))

    def recover(self,exc):
        self.failures+=1
        problem=str(exc).lower()
        if self.subscribed and 'nosuchsubscription' in problem:
            self.unsubscribe()
            self.reset_cab()
            self.status='Koppelen'
            return .25
        if self.subscribed and not any(err in problem for err in
                    ('connectionrefused','unauthor','forbidden','invalidkey','accessdenied')):
            # Even a multi-second game pause can leave both subscriptions intact.
            # Keep their IDs and resume with a single GET when TSW replies again.
            if self.failures==2:logging.info('TSW vertraagd, koppeling behouden (%s)',type(exc).__name__)
            if not self.valid():self.status='Vertraagd'
            if self.failures>=6:
                self.online=False   # refresh key and version without recreating subscriptions
            # A single slow frame already spent the request timeout. Recheck
            # speed promptly once, keeping the increasing backoff on repeats.
            if self.failures==1 and 'timeout' in problem:return .045
            return min(.15*self.failures,.85)
        if self.failures>=2:
            self.online=False
            self.status='Offline'
            self.reset_cab()
            if self.subscribed:self.unsubscribe()
            return 1.8
        return .35

    def watch(self):
        try:
            while not self.stop.is_set():
                self.wake.clear()
                try:
                    delay=self._poll()
                except (KeyError,SimError,OSError,ValueError,TypeError,AttributeError,IndexError) as exc:
                    delay=self.recover(exc)
                if self.valid() and not self.failures and delay<=.28:
                    # Preserve a minimum gap even on a held key. Idle polling
                    # and failure backoff cannot be bypassed by rapid taps.
                    self.stop.wait(min(delay,.045))
                    if not self.stop.is_set():self.wake.wait(max(0,delay-.045))
                else:self.stop.wait(delay)
        finally:
            self.unsubscribe()

    def start(self):
        self.watching=threading.Thread(target=self.watch,daemon=True,name='TSW')
        self.watching.start()

    def close(self):
        self.stop.set()
        self._drop_read()
        self.wake.set()
        if self.watching:self.watching.join(3.5)
        else:self.unsubscribe()
