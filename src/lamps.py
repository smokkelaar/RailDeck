"""Hand-picked lighting controls for the additional row on the lighting page.

All names are local to the current vehicle. Look up writability before use.
Two or more values describe a cycle. A single value is held only until release.
"""
from math import isfinite
import re

if __package__:
    from .profiles import identify
else:
    from profiles import identify


_ON = (0, 1)
_THREE = (0, .5, 1)
_CENTER_OFF = (.5, 1)
_DIM = (.2, .5, .8, 1)
_PRESS = (1,)


def passenger_mode(actor, data):
    """Selected passenger lighting command reported by the active driving trailer.

    A local intensity can be nonzero even with the formation switch off.
    Never infer the light output of the other cars from a local setting.
    """
    if actor != 'RVM_TTC_Doppelstock_766pbzfa_C' or not isinstance(data, dict):
        return None
    local, on = data.get('bIsLocal'), data.get('bIsLightingOn')
    level = data.get('Intensity')
    if type(local) is not bool or type(on) is not bool or type(level) not in (int, float):
        return None
    if local:
        return {0: 'Bak uit', .5: 'Bak dim', 1: 'Bak aan'}.get(level)
    if level == int(on):
        return 'Trein aan' if on else 'Trein uit'
    return None


def rest(node):
    """Neutral position used only when releasing a momentary command."""
    if node in ('TrainLighting', 'PassengerLights', 'PassengerLights (IrregularLever)',
                'PassengerLights_F', 'PassengerLights_B', 'TrainLights_F',
                'TrainLights_B', 'CabLight'):
        return .5
    return 0


def state(train, actor, title, steps, value):
    """Dutch position and illumination for a selector, or None for generic feedback.

    The value is a switch position, not necessarily a brightness. A few rotaries
    have extra positions reachable from the cab but not in the deck cycle.
    """
    if len(steps) < 2 or not isinstance(value, (int, float)) or not isfinite(value):
        return None

    def position(*names, values=steps):
        if len(values) != len(names):
            return None
        index = min(range(len(values)), key=lambda i: abs(values[i] - value))
        name = names[index]
        return name, name not in ('Uit', 'Uit/sluit', 'Ongebruikt')

    if tuple(steps) == _CENTER_OFF:
        # A manual switch can be on at either end.
        return position('Aan', 'Uit', 'Aan', values=_THREE)

    traxx = train in ('BR 146.2', '146 TTC', 'BR 185.2', 'BR 185.5')
    if title == 'Cabine':
        if train == 'LU 1972':
            return position('Uit', 'Links', 'Beide', 'Rechts')
        if train in ('DB 766', '766 TTC', 'ÖBB 4024'):
            return position('Bureau', 'Uit', 'Cabine')
        if traxx or train == 'BR 111':
            return position('Cabine', 'Uit', 'Bureau')
        if train == 'BR 442':
            first = 'Cabine' if 'RVM_KAH_' in str(actor).upper() else 'Aan'
            return position(first, 'Uit', 'Leeslamp')
        if train == 'BR 143':
            return position('Helder', 'Uit', 'Gedimd')

    if title == 'Seinen':
        if train == 'XC 220':
            return position('Uit','Merklicht','Dag','Nacht','Dag res.','Nacht res.',
                            'Alarmsein','Sluitsein','Uit',values=tuple(i/8 for i in range(9)))
        if train == 'SNG 3':
            return position('Uit', 'Aan', 'Merklicht', 'Alarmsein',
                            values=(.225, .45, .775, 1))
        if train in ('DB 766', '766 TTC'):
            return position('Sluitsein', 'Uit', 'Frontsein')
        if traxx:
            return position('Frontsein', 'Sluitsein', 'Ongebruikt', 'Alarm alle',
                            'Alarm merk', 'Ongebruikt', 'Merklicht', 'Ongebruikt',
                            'Frontsein', values=(0, .125, .25, .375, .5, .625, .75, .875, 1))
        if train == 'ICE T':
            return position('Uit', 'Gedimd', 'Normaal', 'Groot licht', 'Groot dim')
        if train == 'ICE 3M':
            return position('Uit', 'Gedimd', 'Normaal', 'Groot dim', 'Groot licht')
        if train == 'BR 425':
            return position('Uit/sluit', 'Merklicht', 'Groot licht')
        if train == 'ÖBB 4024':
            return position('Uit', 'Frontsein', 'Sluitsein', 'Front beide')
        if train in ('802 ×5', '802 ×9'):
            return position('Uit', 'Gedimd', 'Helder', 'Uit', 'Merklicht', 'Sluitsein',
                            'Uit', values=(0, .125, .375, .5, .625, .875, 1))
        if train == 'GWR 150/2':
            return position('Uit', 'Dag', 'Uit', 'Sluitsein', 'Uit', 'Merklicht',
                            'Alarmsein', 'Nacht', 'Uit',
                            values=(0, .125, .25, .375, .5, .625, .75, .875, 1))
        if train == '323 TTC':
            return position('Merklicht', 'Nacht', 'Uit', 'Dag', 'Merklicht',
                            values=(0, .25, .5, .75, 1))
        if train == 'CTC-3':
            return position('Helder', 'Uit', 'Gedimd')
        if train == 'CTC-5':
            return position('Uit', 'Gedimd', 'Fel + bij', 'Merklicht')
        if train in ('Rotem', 'Palm Cloud'):
            return position('Uit', 'Gedimd', 'Fel', 'Fel + bij')
        if train in ('Arrow III', 'NJT ML'):
            return position('Uit', 'Gedimd', 'Helder')

    if title == 'Sterkte':
        if train == 'SNG 3':
            return position('Gedimd', 'Normaal', 'Groot dim', 'Groot licht')
        if train in ('BR 185.2', 'BR 185.5'):
            return position('Sein dim', 'Sein', 'Front dim', 'Front fel',
                            values=(0, .33, .66, 1))
    if title in ('Sein links', 'Sein rechts') and train in ('ICMm 3', 'BR 143'):
        return position('Rood', 'Uit', 'Wit')
    if train == 'BR 294' and title in ('Voor L', 'Voor R', 'Achter L', 'Achter R'):
        return position('Sluitsein', 'Uit', 'Frontsein')
    if train == 'ÖBB 4024' and title == 'Sein direct':
        return position('Wit', 'Normaal', 'Rood')
    if train in ('802 ×5', '802 ×9'):
        if title in ('Leeslamp L', 'Leeslamp R'):
            return position('Uit', 'Gedimd', 'Helder')
        if title == 'Bureau':
            return position('Gedimd', 'Middel', 'Helder')
    if train == 'Arrow III' and title == 'Bijlicht':
        return position('Uit', 'Hand', 'Auto')
    if title == 'Meters':
        if train == 'XC 220':
            return position('Helder', 'Gedimd')
        if train in ('ALP-46', 'ALP-45DP'):
            return position('Uit', 'Gedimd', 'Helder')
    if title in ('Sein voor', 'Sein achter'):
        if train in ('GP38-2', 'SD40-2'):
            return position('Uit', 'Gedimd', 'Middel', 'Fel')
        if train == 'SD40 TTC':
            return position('Uit', 'Gedimd', 'Middel', 'Fel', 'Fel + bij')
        if train == 'AC4400' and title == 'Sein voor':
            return position('Uit', 'Gedimd', 'Fel', 'Fel + bij')
        if train in ('HSP46', 'F40PH') and title == 'Sein voor':
            return position('Uit', 'Gedimd', 'Fel + bij')
        if train in ('HSP46', 'F40PH', 'AC4400', 'ALP-46', 'ALP-45DP'):
            return position('Uit', 'Gedimd', 'Helder')
    return None


def for_cab(actor, cab=''):
    """Return at most eight named commands for this exact actor and cab end."""
    train = identify(actor)['short']
    key = str(actor).rstrip("'").rsplit('.', 1)[-1].rsplit('/', 1)[-1].upper()
    key = re.sub(r'_C_\d+$', '_C', key)
    if cab not in ('F','B'):
        cab = ''
    result = {}

    def add(title, node, values=_ON):
        result[title] = (node, values)

    def rocker(node, label='Trein'):
        add(label+' aan', node, (1,))
        add(label+' uit', node, (0,))

    def buttons(on, off):
        add('Trein aan', on, _PRESS)
        add('Trein uit', off, _PRESS)

    if train == 'ICMm 3':
        add('Reizigers', 'TrainLights')
        add('Cabine', 'CabLight')
        add('Bij deur', 'CabLightDoor')
        add('Meters', 'GaugeLights')
        add('Dimmer', 'GaugeLightDimmer', _DIM)
        add('Sein links', 'HeadLightLeft', _THREE)
        add('Topsein', 'HeadLightCenter')
        add('Sein rechts', 'HeadLightRight', _THREE)
    elif train == 'SNG 3':
        rocker('TrainLighting')
        add('Leeslamp', 'ReadingLight')
        add('Leessterkte', 'ReadingLightDimmer', (0, *_DIM))
        add('Cabine', 'CabLight')
        add('Seinen', 'SignalLights', (.225, .45, .775))
        add('Sterkte', 'HeadLightIntensity', (0, .333, .666, 1))

    # Central European passenger units and driving trailers.
    elif train in ('DB 766','766 TTC'):
        buttons('FormationLights_On', 'FormationLights_Off')
        add('Bak aan', 'LocalLight_FullIntensity', _PRESS)
        add('Bak dim', 'LocalLight_HalfIntensity', _PRESS)
        add('Bak uit', 'LocalLight_Off', _PRESS)
        add('Cabine', 'CabLights', _THREE)
        add('Meters', 'InstrumentLights', _CENTER_OFF)
        add('Seinen', 'SignalLights', _THREE)
    elif train == 'BR 442':
        # Older route versions expose the component kind as part of the node.
        old = not key.startswith('RVM_DLG_')
        rocker('PassengerLights' + (' (IrregularLever)' if key.startswith('RVM_DRA_') else ''))
        add('Cabine', 'CabinLights' + (' (Irregular Lever)' if old else ''), _THREE)
        suffix = ' (Simple Lever)' if old else ''
        add('Leessterkte', 'CabinLightsDimmer'+suffix, _DIM)
        add('Meters', 'InstrumentLightsDimmer'+suffix, _DIM)
    elif train == 'BR 425':
        rocker('PassengerLights')
        rocker('CabLight', 'Cabine')
        add('Leeslamp', 'CabSpotLight')
        add('Leessterkte', 'CabSpotLightDimmer', (.2, .32, .5, .8, 1))
        add('Meters', 'GaugeLightsDimmer', (0, *_DIM))
        add('Seinen', 'Headlights', _THREE)
    elif train in ('ICE T','ICE 3M'):
        add('Cabine', 'CabLights')
        if train == 'ICE T':
            add('Bureau', 'DeskLight')
            add('Bureau +', 'DeskLightIncrease', _PRESS)
            add('Bureau −', 'DeskLightDecrease', _PRESS)
        else:
            for label, stem in (('Meters','GaugeLights'),('Melders','IndicatorLights')):
                add(label+' +', stem+'Increase', _PRESS)
                add(label+' −', stem+'Decrease', _PRESS)
        add('Seinen', 'Headlights', (0, .25, .5, .75, 1))
    elif train == 'ÖBB 4024':
        add('Reizigers', 'TrainLightSwitch', _CENTER_OFF)
        add('Cabine', 'CabLightSwitch', _THREE)
        add('Bureau', 'DeskLightDimmer', _DIM)
        add('Meters', 'InstrumentLightSwitch', _CENTER_OFF)
        add('Metersterk.', 'InstrumentLightDimmer', _DIM)
        add('Seinen', 'SignalLights', (2/3, 1, 1/3, 0))
        add('Sein direct', 'SignalLightsDirect', _THREE)

    # Double-ended locos. Never fall back to the front cab on a missing end.
    elif cab and train in ('BR 146.2','146 TTC','BR 185.2','BR 185.5'):
        if train in ('BR 146.2','146 TTC'):
            rocker('PassengerLights_'+cab)
        add('Cabine', 'CabLights_'+cab, _THREE)
        add('Bureau', 'ConsoleLights_'+cab)
        add('Dimmer', 'ConsoleLightsDimmer_'+cab, _DIM)
        add('Meters', 'InstrumentLights_'+cab, _CENTER_OFF)
        # Skip unused and hazard positions.
        add('Seinen', 'SignalLights_'+cab, (0, .125, .75))
        if train in ('BR 185.2','BR 185.5'):
            add('Sterkte', 'HeadlightBrightness_'+cab, (0,.33,.66,1) if train=='BR 185.2' else (.33,.66,1))
        else:
            add('Groot licht', 'HighBeamLight_'+cab)
    elif cab and train == 'BR 143':
        rocker('TrainLights_'+cab)
        add('Bureau', 'DeskLight_'+cab, _CENTER_OFF)
        add('Meters', 'InstrumentLights_'+cab, _CENTER_OFF)
        if key.startswith('RVM_DRA_'):add('Cabine', 'CabLight_'+cab, _THREE)
        else:add('Paneel', 'ConsoleLight_'+cab+'L')
        if key.startswith('RVM_DRA_'):
            add('Sein links', 'Headlight_'+cab+'L', _THREE)
            add('Topsein', 'Headlight_'+cab+'C', _CENTER_OFF)
            add('Sein rechts', 'Headlight_'+cab+'R', _THREE)
        else:
            add('Sein links', 'SignalLightLeft_'+cab, _THREE)
            add('Topsein', 'SignalLightMiddle_'+cab)
            add('Sein rechts', 'SignalLightRight_'+cab, _THREE)
    elif cab and train == 'BR 111':
        add('Reizigers', 'TrainLights_'+cab, _CENTER_OFF)
        add('Cabine', 'CabLight_'+cab, _THREE)
        add('Bureau', 'DeskLight_R_'+cab, _CENTER_OFF)
        add('Dimmer', 'DeskLightDimmer_'+cab, _DIM)
        add('Meters', 'InstrumentLights_'+cab, _CENTER_OFF)
        for label, side in (('Sein links','L'),('Topsein','M'),('Sein rechts','R')):
            add(label, 'SignalLight_'+side+'_'+cab)
    elif cab and train == 'ÖBB 1116':
        rocker('TrainLights_'+cab)
        add('Leeslamp', 'ReadingLight_'+cab, _CENTER_OFF)
        add('Bureau', 'ClipBoardLightSwitch_'+cab)
        add('Cabine L', 'CabLight_'+cab+'L')
        add('Cabine R', 'CabLight_'+cab+'R')
        add('Meters +', 'InstrumentLightsIncrease_'+cab, _PRESS)
        add('Meters −', 'InstrumentLightsDecrease_'+cab, _PRESS)
    elif train in ('BR 294','BR 363'):
        multi = train == 'BR 294'
        add('Cabine', 'CabLight', _CENTER_OFF if multi else _ON)
        add('Meters', 'InstrumentLight' if multi else 'InstrumentLights',
            _CENTER_OFF if multi else _ON)
        # One shared driver's desk with separate front and rear light switches.
        for end, letter in (('Voor','F'),('Achter','B')):
            for side, part in ((' L','L'),(' top','C'),(' R','R')):
                values = (_CENTER_OFF if part=='C' else _THREE) if multi else _ON
                add(end+side, 'Headlight_'+letter+part, values)

    # UK. Class 153 distinguishes the large and small cabs, not F and B.
    elif train in ('153 PRM','153 Lite'):
        for side in ('L','S'):
            add('Trein aan '+side, side+'_SaloonLightsOn_PushButton', _PRESS)
            add('Trein uit '+side, side+'_SaloonLightsOff_PushButton', _PRESS)
            add('Cabine '+side, side+'_CabLights_PushButton')
            add('Bord '+side, side+'_NoticeBoardLight_PushButton')
    elif train in ('TfW 150/2','GWR 150/2'):
        buttons('TrainLights_PushButton', 'TrainLightsOff_PushButton')
        add('Bureau', 'ClipboardLightSwitch_PushButton')
        add('Cabine', 'CabLights_PushButton')
        add('Personeel', 'CrewLights_PushButton')
        add('Meters', 'InstrumentLightSwitch_PushButton')
        add('Merklicht', 'MarkerLightSwitch_PushButton')
        if train == 'TfW 150/2':
            add('Sluitsein', 'TailLightSwitch_PushButton')
        else:
            add('Seinen', 'HeadlightSwitch_IrregularLever', (0,.125,.375,.625,.875))
    elif train == 'XC 220':
        add('Seinen','Head/MarkerLights',tuple(i/8 for i in range(8)))
        add('Bureau', 'ClipboardLight')
        add('Cabine', 'MainCabLight')
        add('Bijlicht', 'AuxiliaryCabLighting')
        add('Meters', 'InstrumentLights')
    elif train in ('802 ×5','802 ×9'):
        for side in ('L','R'):
            add('Leeslamp '+side, 'ReadingLightSwitch_'+side+'(IrregularLever)', _THREE)
        add('Bureau', 'DeskIlluminationSwitch(IrregularLever)', _THREE)
        add('Cabine', 'MainCabLighting')
        add('Midden', 'CentralCabLight(PushButton)')
        add('Spot', 'CabDownLight(PushButton)')
        add('Seinen', 'HeadLights(IrregularLever)', (0,.125,.375,.625,.875))
    elif train == 'LU 1972':
        # The set button operates ventilation and heat as well as saloon lights.
        add('Licht+lucht', 'SaloonLightHeatVentSetButton', _PRESS)
        add('Trein uit', 'SaloonLightTripButton', _PRESS)
        # Live InputValue differs from the generic four-notch definition.
        add('Cabine', 'CabLight', (0,-.5,-1,.5))
    elif train == '323 TTC':
        buttons('AuxLighting_On', 'AuxLighting_Off')
        add('Bureau', 'ClipBoardLight')
        add('Cabine', 'CabLights')
        # Both endpoints are markers. TSW reports 0 even after writing 1.
        add('Seinen', 'HeadlightsMarkerLights', (0,.25,.5,.75))
        add('Sluitsein', 'TailLights')
    elif train == '66 TTC' and cab:
        for label, stem in (('Bureau','Desk'),('Cabine','Cab'),('Meters','Instrument'),('Sluitsein','Tail')):
            add(label, cab+'_'+stem+'Lights (Toggle Button)')
        add('Dimmer', cab+'_InstrumentLightDimmer (Simple Lever)', _DIM)
    elif train == '8F TTC':
        for n in range(4):
            add('Lamp '+str(n+1), 'HeadcodeLamp_'+str(n), _PRESS)

    # North American desks.
    elif train == 'CTC-3':
        add('Cabine', 'CabLightsPB')
        add('Trap', 'StepLights')
        add('Seinen', 'HeadlightSwitch', _THREE)
        add('Merklicht', 'MarkerLightsPB')
    elif train == 'CTC-5':
        add('Balkon', 'VestibuleLightSwitch')
        add('Trap', 'StepLight')
        add('Nummer', 'NumberLight')
        add('Cabine', 'CabLight')
        add('Meters', 'GaugeLight')
        add('Seinen', 'Headlights', (0,.33,.66,1))
    elif train == 'HSP46':
        add('Leeslamp R', 'ReadingLight_FR')
        add('Leeslamp L', 'ReadingLight_FL')
        add('Cabine', 'CabLight')
        add('Meters', 'GaugeLights')
        add('Sein voor', 'FrontHeadlights', _THREE)
        add('Sein achter', 'RearHeadlights', _THREE)
        add('Merk voor', 'FrontMarkerLights')
        add('Merk achter', 'RearMarkerLights')
    elif train == 'F40PH':
        add('Cabine R', 'CabLight_R')
        add('Cabine L', 'CabLight_L')
        add('Meters', 'GaugeLights')
        add('Trap', 'StepLights')
        add('Sein voor', 'HeadlightsFront', _THREE)
        add('Sein achter', 'HeadlightsRear', _THREE)
        add('Merk voor', 'FrontMarkerLights')
        add('Merk achter', 'RearMarkerLights')
    elif train in ('Rotem','Palm Cloud'):
        add('Leeslamp', 'CabSpotLight')
        add('Cabine', 'CabLight')
        add('Meters', 'GaugeLightDimmer', _DIM)
        add('Nummer', 'NumberLights')
        add('Seinen', 'HeadAuxLight', (0,.33,.667,1))
        add('Merklicht', 'MarkerLights')
    elif train == 'NJT ML':
        add('Leeslamp', 'CabReadingLight')
        add('Leessterkte', 'ReadingLightDimmer', (.1, *_DIM))
        add('Kaartlamp', 'MapLight')
        add('Cabine', 'CabLight')
        add('Meters', 'GuageLightDimmer', (.1, *_DIM))
        add('Balkon', 'VestibuleLightSwitch')
        add('Seinen', 'Headlights', _THREE)
        add('Merklicht', 'MarkerLight')
    elif train == 'Arrow III':
        for n in '123':
            add('Licht '+n, 'MainLightSwitchNo'+n)
        add('Balkon', 'VestibuleLight')
        add('Trap', 'StepLights')
        add('Seinen', 'HeadlightSwitch', _THREE)
        add('Merklicht', 'MarkerAndBullseyeLights')
        add('Bijlicht', 'DitchLights', _THREE)
    elif train == 'ALP-45DP' or (train == 'ALP-46' and cab):
        suffix = '_'+cab if train == 'ALP-46' else ''
        add('Bureau R', 'DeskLightRight'+suffix)
        add('Bureau L', 'DeskLightLeft'+suffix)
        add('Instap', 'BoardingLights'+suffix)
        add('Meters', 'GaugeLights'+suffix, _THREE)
        add('Sein voor', 'HeadlightsFront'+suffix, _THREE)
        add('Sein achter', 'HeadlightsRear'+suffix, _THREE)
        add('Merklicht', 'MarkerLights'+suffix)
        if not suffix:add('Merk achter', 'MarkerLightsRear')
    elif train == 'AC4400':
        add('Bureau R', 'DeskLight_R')
        add('Bureau L', 'DeskLight_L')
        add('Dimmer R', 'DeskLightDimmer_R', _DIM)
        add('Cabine', 'CabLight_C')
        add('Meters', 'GageLights')
        add('Sein voor', 'HeadlightsFront', (0,.3,.6,1))
        add('Sein achter', 'HeadlightsBack', _THREE)
    elif train in ('GP38-2','SD40-2','SD40 TTC'):
        gp = train == 'GP38-2'
        for side in ('R','L'):
            add('Cabine '+side, ('CabLight' if gp else 'CabLight_')+side)
        add('Meters', 'GaugeLights')
        add('Trap', 'StepLights')
        add('Nummer', 'NumberLights_F')
        if gp:
            add('Sein voor', 'FrontHeadlight', (0,1/3,2/3,1))
            add('Sein achter', 'RearHeadlight', (0,1/3,2/3,1))
        else:
            values = (0,.2,.6,1) if train == 'SD40-2' else (0,.25,.5,.75,1)
            add('Sein voor', 'Headlight_F', values)
            add('Sein achter', 'Headlight_B', values)
        if train != 'SD40 TTC':add('Bijlicht','DitchLights')
    return result
