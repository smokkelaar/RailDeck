"""Directe InputValue-koppelingen. Controleer schrijfbaarheid in de actieve cabine."""

if __package__:
    from .profiles import identify
    from . import doors, steam_cab
else:
    from profiles import identify
    import doors
    import steam_cab


_SWITCH = (0, 1)
_INVERTED_SWITCH = (1, 0)
_BUTTON = (1, 0)
_ROCKER = (1, .5)
_STEAM_SAND = (-1, 0, 1)

_COMMUTER = {
    'USCutIn': 'AutomaticBrakeCutoutValve',
    'USEngineRun': 'EngineRunFuse',
    'USGenerator': 'GeneratorFieldFuse',
    'USTraction': 'Fuse_TractionControl',
}
_DIESEL = {'USEngineRun':'EngineRun','USGenerator':'GeneratorField'}
US_START = frozenset((*_COMMUTER,'USControl','USCabSetup'))
TRI_RAIL_SWITCHES = ('USEngineRun','USGenerator','USControl')


def startup(train):
    """Cab-specific contacts for enabling the train from the lead cab."""
    if train=='HSP46':
        nodes={'USCutIn':'BrakeModeSwitch',**_DIESEL,'USControl':'Control'}
    elif train=='F40PH':
        nodes={'USCutIn':'CutOffValve',**_DIESEL,'USControl':'ControlAndFuelPump'}
    elif train=='NJT ML':
        nodes=_DIESEL
    elif train in ('Rotem','Palm Cloud'):
        nodes={'USCutIn':'AutomaticBrakeCutOut',**_DIESEL,'USControl':'FuelPump','USCabSetup':'CabSetup'}
    elif train=='AC4400':
        nodes={**_DIESEL,'USControl':'ControlSwitch'}
    elif train=='GP38-2':
        nodes={'USEngineRun':'EngineRun','USGenerator':'GenField','USControl':'ControlFuelP'}
    elif train in ('SD40 TTC','SD40-2'):
        nodes={**_DIESEL,'USControl':'ControlFuelPump'}
    elif train in ('CTC-3','Arrow III'):
        nodes={k:v for k,v in _COMMUTER.items() if k!='USTraction' or train=='Arrow III'}
    else:return {}
    return {name:(node,_SWITCH) for name,node in nodes.items()}


def freight_valves(train):
    """Train brake mode and independent brake lead/trail selector."""
    if train not in ('GP38-2','SD40-2','SD40 TTC','AC4400'):return {}
    valve='CutOffPilotValve' if train in ('SD40-2','SD40 TTC') else 'BrakeCutoutValve'
    # The SD40-2 uses raw valve positions, unlike the GP38-2's 0..1 scale.
    levels=(0,1) if train=='AC4400' else (0,1,2) if train in ('SD40-2','SD40 TTC') else (0,.5,1)
    return {'USFreight':(valve,levels),'USLead':('MU-2A_Valve',levels)}


def freight_target(train,role,current):
    """Only enable Freight/Lead. Passenger mode and trailing setups need the cab."""
    binding=freight_valves(train).get(role)
    if not binding or type(current) not in (int,float) or current not in binding[1]:
        return None
    if role=='USFreight' and current==0:return binding[1][1]
    if role=='USLead' and current!=0:return 0
    return None


def sander(train, cab):
    """Only momentary Sand contacts. Never lead-axle switches or fuses."""
    if train in ('323 TTC','Arrow III','CTC-3','Palm Cloud','Rotem','SD40 TTC','XC 220'):
        return 'Sander'
    if train=='CTC-5':return 'CarSand'
    if train in ('AC4400','F40PH','GP38-2','SD40-2'):return 'Sand'
    if train=='BR 294' and cab in ('L','R'):return 'Sand_'+cab
    if train in ('153 PRM','153 Lite') and cab in ('L','S'):return cab+'_Sander_PushButton'
    if train in ('GWR 150/2','TfW 150/2'):return 'Sanding_PushButton'
    if train in doors.INTERCITY:return 'Sander(PushButton)'
    return None


def steam_sand_position(d):
    """Signed lever feedback for the 8F only. Never infer it from a sand button."""
    if d.get('demo'):
        value=d.get('SteamSand',0)
    else:
        seat=d.get('_id')
        if (not isinstance(seat,(tuple,list)) or len(seat)!=4
                or seat[1]!=d.get('class') or seat[2] in ('',None)
                or (d.get('_profile') or {}).get('short')!='8F TTC'
                or not steam_cab._matches(seat[1],seat[3])
                or (d.get('_nodes') or {}).get('SteamSand')!='Sander'
                or (d.get('_special') or {}).get('SteamSand')!=_STEAM_SAND):
            return None
        value=d.get('SteamSand')
    if type(value) in (float,int) and -1<=value<=1:
        return value


def bell(train, cab):
    """The latched exterior bell, separate from the conductor's call button."""
    if train=='ALP-46' and cab in ('F','B'):return 'Bell_'+cab
    if train=='NJT ML':return 'UndercarBell'
    if train in ('CTC-3','CTC-5','F40PH','ALP-45DP','Arrow III',
                 'AC4400','GP38-2','SD40-2','SD40 TTC','Rotem','Palm Cloud'):
        return 'Bell'
    return None


def wiper_labels(train):
    """Nederlandse wisserstanden in toetsvolgorde, per korte profielnaam."""
    if train in ('ICE 3M', 'ICE T'):
        return ('Uit', 'Parkeer', 'Interval', 'Aan')
    if train in ('DB 766', '766 TTC'):
        return ('Parkeer', 'Uit', 'Interval', 'Aan')
    if train == 'BR 425':
        return ('Uit', 'Parkeer', 'Aan', 'Interval')
    if train == 'BR 143':
        return ('Uit', 'Aan')
    if train == 'BR 111':
        return ('Parkeer', 'Uit', 'Continu', 'Int. snel', 'Int. traag')
    if train in ('BR 146.2', '146 TTC', 'BR 185.2', 'BR 185.5'):
        return ('Uit', 'Interval', 'Aan')
    if train in ('SNG 3', 'ÖBB 1116', 'ÖBB 4024', 'XC 220', 'ALP-45DP', 'ALP-46'):
        return ('Uit', 'Interval', 'Langzaam', 'Snel')
    if train in ('GWR 150/2', 'TfW 150/2', 'HSP46', 'NJT ML','153 PRM','153 Lite'):
        return ('Uit', 'Langzaam', 'Snel')
    if train in ('802 ×5', '802 ×9'):
        return ('Uit', '5', '10', '25', '40', '60')
    if train == '323 TTC':
        return ('Uit', 'Interval 1', 'Interval 2', 'Langzaam', 'Snel')
    if train == 'CTC-5':
        return ('Uit', 'Int. lang', 'Int. kort', 'Langzaam', 'Snel')
    if train == 'LU 1972':
        return ('Parkeer', 'Aan')
    return ()


def for_cab(actor, cab):
    """Geef per rol de node en standen in de volgorde van de bediening.

    Schakelaars hebben (uit, aan), momentcontacten (ingedrukt, rust).
    """
    train = identify(actor)['short']
    end = '_' + cab if cab in ('F', 'B') else ''
    controls = {}

    def switches(pzb, sifa, values=_SWITCH):
        controls['PZBSwitch'] = (pzb, values)
        controls['SifaSwitch'] = (sifa, values)

    def pzb(suffix='', release=_ROCKER, override=_BUTTON):
        controls['PZBAck'] = ('PZB_Acknowledge' + suffix, _ROCKER)
        controls['PZBRelease'] = ('PZB_Release' + suffix, release)
        if override:
            controls['PZBOverride'] = ('PZB_Override' + suffix, override)

    if train in ('ICE 3M', 'ICE T'):
        switches('PZBIsolationSwitch', 'SifaIsolationSwitch')
        pzb()
        controls['Wipers'] = ('WiperControl', (0, .33, .66, 1))
    elif train in ('BR 146.2', '146 TTC', 'BR 185.2', 'BR 185.5'):
        # Dezelfde zekeringen op de 185 hebben een omgekeerde polariteit.
        polarity = _INVERTED_SWITCH if train in ('BR 185.2', 'BR 185.5') else _SWITCH
        switches('PZB_FuseControl', 'Sifa_FuseControl', polarity)
        if end:
            controls['ParkApply'] = ('ParkingBrake_Apply' + end, (1, 0))
            controls['ParkRelease'] = ('ParkingBrake_Release' + end, (1, 0))
            pzb(end)
            controls['Wipers'] = ('WiperSwitch' + end, (0, .5, 1))
    elif train in ('BR 143', 'BR 111'):
        if train == 'BR 143':
            switches('PZB_Switch', 'Sifa_Switch')
            reset = 'SifaReset'
        else:
            switches('PZB_FuseControl', 'Sifa_FuseControl')
            reset = 'SifaResetPedal'
        if end:
            pzb(end, override=_ROCKER)
            controls['EmergencyValve'] = ('EmergencyBrakeValve' + end, _SWITCH)
            controls['AlertAck'] = (reset + end, _BUTTON)
            if train == 'BR 111':
                controls['Wipers'] = ('WiperSwitch' + end + 'R', (0, .25, .5, .75, 1))
                controls['WiperLeft'] = ('WiperSwitch' + end + 'L', (0, .25, .5, .75, 1))
            elif train == 'BR 143':
                # The shared Wipers_F/B node is disabled on both route versions.
                controls['Wipers'] = ('Wiper' + end + 'L', _SWITCH)
                controls['WiperRight'] = ('Wiper' + end + 'R', _SWITCH)
    elif train in ('BR 294', 'BR 363'):
        # Links/rechts is niet af te leiden uit voor/achter.
        switches('PZB_Breaker', 'Fuse_Sifa')
    elif train in ('DB 766', '766 TTC'):
        controls['EmergencyValve'] = ('EmergencyBrake', _SWITCH)
        switches('PZB_Fuse', 'Sifa_FuseControl')
        pzb(release=_BUTTON)
        controls['Wipers'] = ('Wipers', (0, .33, .66, 1))
    elif train == 'BR 425':
        switches('Isolate_PZB', 'Isolate_Sifa')
        pzb()
        controls['Wipers'] = ('WiperSetting', (0, .33, .66, 1))
    elif train == 'BR 442':
        name = str(actor).rstrip("'").rsplit('.', 1)[-1].rsplit('/', 1)[-1].upper()
        plain = name.startswith('RVM_DLG_')
        switch = '' if plain else ' (SimpleLever)'
        lever = '' if plain else ' (IrregularLever)'
        button = '' if plain else ' (Push Button)'
        switches('PZBIsolationSwitch' + switch, 'SifaIsolationSwitch' + switch)
        controls['PZBAck'] = ('PZBAcknowledge' + lever, _BUTTON)
        controls['PZBRelease'] = ('PZBRelease' + lever, _BUTTON)
        controls['PZBOverride'] = ('PZBOverride' + button, _BUTTON)
    elif train == 'ÖBB 1116':
        # PZB_Switch is inactief en de bevelknop is een tuimelschakelaar.
        controls['PZBSwitch'] = ('PZBLockSwitch(Isolation)', _INVERTED_SWITCH)
        controls['SifaSwitch'] = ('SifaSwitch', _SWITCH)
        if end:
            controls['ParkApply'] = ('ParkingBrakeApply' + end, _BUTTON)
            controls['ParkRelease'] = ('ParkingBrakeRelease' + end, _BUTTON)
            pzb(end, override=None)
            controls['Wipers'] = ('Wiper' + end, (0, .33, .66, 1))
    elif train == 'ÖBB 4024':
        controls['ParkApply'] = ('ParkingBrakeApply', _BUTTON)
        controls['ParkRelease'] = ('ParkingBrakeRelease', _BUTTON)
        controls['DoorSide'] = ('DoorsSideSelectionSwitch', (0,.25,.5,.75,1))
        switches('PZBFuseControl', 'SifaFuseControl')
        controls['PZBAck'] = ('PZBAcknowledge', _ROCKER)
        controls['PZBRelease'] = ('PZBRelease', _ROCKER)
        controls['PZBOverride'] = ('PZBOverride', _ROCKER)
        controls['AlertAck'] = ('SifaPedal', _BUTTON)
        # Bij deze drie typen ligt Uit tussen twee wisstanden.
        controls['Wipers'] = ('WiperSwitch', (1/3, 0, 2/3, 1))
    elif train == 'XC 220':
        controls['DRASwitch'] = ('DRA', _SWITCH)
        controls['AWSAck'] = ('AWS/TPWS_Reset', _BUTTON)
        controls['AWSSwitch'] = ('AWS_Isolation', _INVERTED_SWITCH)
        controls['DSDSwitch'] = ('DSD_Isolation', _INVERTED_SWITCH)
        controls['Wipers'] = ('WindscreenWiper', (.333, 0, .666, 1))
    elif train in ('153 PRM','153 Lite') and cab in ('L','S'):
        controls['AWSAck'] = (cab+'_AWSAcknowledge_PushButton', _BUTTON)
        controls['DRASwitch'] = (cab+'_DRA_PushButton', _SWITCH)
        controls['Wipers'] = (cab+'_DriverWasher_IrregularLever', (.5, 0, 1))
    elif train in ('GWR 150/2', 'TfW 150/2'):
        controls['DRASwitch'] = ('DRA', _SWITCH)
        controls['AWSAck'] = ('AWS_Reset_PushButton', _BUTTON)
        dsd = 'DSD_Iso' if train == 'GWR 150/2' else 'DSD_Isolation_PushButton'
        controls['DSDSwitch'] = (dsd, _SWITCH)
        controls['Wipers'] = ('Wipers_IrregularLever', (.5, 1, 0))
    elif train in ('802 ×5', '802 ×9'):
        controls['DRASwitch'] = ('DRA(PushButton)', _SWITCH)
        controls['AWSAck'] = ('AWS_Acknowledge(PushButton)', _BUTTON)
        controls['AWSSwitch'] = ('AWSIsolation(SimpleLever)', _INVERTED_SWITCH)
        controls['DSDSwitch'] = ('DSDIsolation(SimpleLever)', _INVERTED_SWITCH)
        controls['Wipers'] = ('WindscreenWiperSpeed(IrregularLever)', (0, .2, .4, .6, .8, 1))
    elif train == '323 TTC':
        controls['DRASwitch'] = ('DRA_Switch', _SWITCH)
        controls['AWSAck'] = ('AWS_Reset', _BUTTON)
        controls['AWSSwitch'] = ('AWS_Isolation', _INVERTED_SWITCH)
        controls['DSDSwitch'] = ('DSD_Isolation', _INVERTED_SWITCH)
        controls['Wipers'] = ('WiperControl', (0, .25, .5, .75, 1))
    elif train == '66 TTC' and end:
        controls['AWSAck'] = (cab + '_AWS_Acknowledgement (Push Button)', _BUTTON)
        controls['ParkApply'] = ('ParkingBrakeApply'+end, _BUTTON)
        controls['ParkRelease'] = ('ParkingBrakeRelease'+end, _BUTTON)
    elif train == 'LU 1972':
        controls['Wipers'] = ('WindowWiperControl', (0, 1))
    elif train in ('CTC-3', 'CTC-5', 'F40PH', 'Arrow III', 'AC4400', 'GP38-2',
                   'SD40-2', 'SD40 TTC', 'Rotem', 'Palm Cloud', 'NJT ML'):
        controls['AlertAck'] = ('AlerterReset', _BUTTON)
        if train == 'CTC-5':
            controls['USCutInButton'] = ('BrakeCut-InButton', _BUTTON)
            controls['Wipers'] = ('WindshieldWiperControl', (0, .25, .5, .75, 1))
        elif train == 'NJT ML':
            controls['USCutInButton'] = ('BrakeCut-InButton', _BUTTON)
            controls['Wipers'] = ('WiperRight', (0, .5, 1))
    elif train == 'ALP-46' and end:
        controls['USCutInButton'] = ('BrakeCutIn_B' if end == '_B' else 'BrakeCutIn', _BUTTON)
        controls['AlertAck'] = ('AlerterAcknowledge' + end, _BUTTON)
        controls['Wipers'] = ('WindshieldWiperRight' + end, (0, .333, .666, 1))
    elif train == 'ALP-45DP':
        controls['USCutInButton'] = ('BrakesCutIn', _BUTTON)
        controls['PantoSwitch'] = ('PantographSwitch', (0,.5,1))
        controls['Wipers'] = ('WiperControlOperatorSide', (0, .333, .666, 1))
    elif train == 'HSP46':
        controls['AlertAck'] = ('ResetAlerter', _BUTTON)
        controls['Wipers'] = ('WiperSwitch', (0, .5, 1))

    if train in ('HSP46','F40PH'):
        on,off=(('ParkingBrake_On','ParkingBrake_Off') if train=='HSP46' else
                ('ParkingBrakeSet','ParkingBrakeRelease'))
        controls['ParkApply']=(on,_BUTTON)
        controls['ParkRelease']=(off,_BUTTON)
    controls.update(doors.controls(train,cab))
    if train=='8F TTC' and steam_cab._matches(actor,cab):
        controls.update(steam_cab.for_cab(actor,cab))
        controls['SteamSand']=('Sander',_STEAM_SAND)
    controls.update(startup(train))
    controls.update(freight_valves(train))
    sand=sander(train,cab)
    if sand:controls['Sander']=(sand,_BUTTON)
    chime=bell(train,cab)
    if chime:controls['Bell']=(chime,_SWITCH)
    return controls
