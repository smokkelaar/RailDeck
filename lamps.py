"""Hand-picked lighting controls for the additional row on the lighting page.

All names are local to the current vehicle. Look up writability before use.
Two or more values describe a cycle. A single value is held only until release.
"""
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


def rest(node):
    """Neutral position used only when releasing a momentary command."""
    if node in ('TrainLighting', 'PassengerLights', 'PassengerLights (IrregularLever)',
                'PassengerLights_F', 'PassengerLights_B', 'TrainLights_F',
                'TrainLights_B', 'CabLight'):
        return .5
    return 0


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
        add('Cabine', 'CabLight', (0,1/3,2/3,1))
    elif train == '323 TTC':
        buttons('AuxLighting_On', 'AuxLighting_Off')
        add('Bureau', 'ClipBoardLight')
        add('Cabine', 'CabLights')
        add('Seinen', 'HeadlightsMarkerLights', (.5,.75,.25,1))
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
