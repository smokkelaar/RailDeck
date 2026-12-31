"""Veercontacten van tyfoon, fluit en seinzoemer. Waarden zijn InputValue."""

if __package__:
    from .profiles import identify
else:
    from profiles import identify


_PRESS = (1, 0)


def _rocker(node, *, high=1, low=0, rest=.5):
    return {'HornHigh': (node, (high, rest)), 'HornLow': (node, (low, rest))}


def for_cab(actor, cab):
    """Geef per rol (node, (indrukken, loslaten)). HornHigh is ook de enkele toon.

    Buzzer is de seinzoemer. Buitenbellen met een vaste aan/uitstand of aparte
    start- en stopknoppen kunnen niet met dit momentcontact worden bediend.
    """
    train = identify(actor)['short']
    end = cab if cab in ('F', 'B') else ''
    name = str(actor).rstrip("'").rsplit('.', 1)[-1].rsplit('/', 1)[-1].upper()

    if train in ('ICE 3M', 'ICE T'):
        return _rocker('Horn')
    if train in ('DB 766', '766 TTC'):
        return _rocker('Horn_FR')
    if train in ('BR 146.2', '146 TTC', 'BR 185.2', 'BR 185.5', 'ÖBB 1116') and end:
        return _rocker('Horn_' + end + 'R')
    if train == 'BR 143' and end:
        contacts = _rocker('Horn_' + end)
        if name.startswith('RVM_DRA_'):
            contacts['Buzzer'] = ('SignalDevice_' + end + 'R', _PRESS)
        return contacts
    if train == 'BR 111' and end:
        # Beide uiteinden van deze hendel geven dezelfde toon.
        return {'HornHigh': ('Horn_' + end + 'R', (1, .5))}
    if train == 'BR 442':
        suffix = '' if name.startswith('RVM_DLG_') else ' (Push Button)'
        return {'HornHigh': ('HornHigh' + suffix, _PRESS),
                'HornLow': ('HornLow' + suffix, _PRESS)}
    if train == 'ÖBB 4024':
        return {'HornHigh': ('HornButtonH', _PRESS), 'HornLow': ('HornButtonT', _PRESS)}

    if train in ('GWR 150/2', 'TfW 150/2'):
        return {**_rocker('WarningHorn'), 'Buzzer': ('Signal_Cab_PushButton', _PRESS)}
    if train in ('153 PRM','153 Lite') and cab in ('L','S'):
        return _rocker(cab+'_Horn_IrregularLever',high=0,low=1)
    if train in ('802 ×5', '802 ×9'):
        return {**_rocker('Horn(IrregularLever)'), 'Buzzer': ('DoorBuzzer_L(PushButton)', _PRESS)}
    if train == '323 TTC':
        return {**_rocker('Horn', high=0, low=1), 'Buzzer': ('DoorControlPanel_Buzzer_L', _PRESS)}
    if train == '66 TTC' and end:
        return _rocker('EngineersHorn_' + end + ' (Irregular Lever)')
    # Deze twee hebben een bereik van -1 tot +1 en nul als ruststand.
    if train == 'XC 220':
        return {**_rocker('Horn_L', low=-1, rest=0), 'Buzzer': ('CabSignalBuzzer', _PRESS)}
    if train == 'LU 1972':
        return _rocker('WhistleLever', high=-1, low=1, rest=0)
    if train == '8F TTC':
        return {'HornHigh': ('Whistle', _PRESS)}

    if train in ('CTC-3', 'CTC-5', 'Arrow III', 'ALP-45DP', 'NJT ML', 'GP38-2',
                 'SD40-2', 'SD40 TTC', 'Rotem', 'Palm Cloud'):
        return {'HornHigh': ('Horn', _PRESS)}
    if train == 'AC4400':
        return {'HornHigh': ('Horn_R', _PRESS)}
    if train == 'ALP-46' and end:
        return {'HornHigh': ('HornFootSwitch_' + end, _PRESS)}
    if train == 'HSP46':
        # The second direction starts a crossing sequence instead of a low note.
        return {'HornHigh': ('Horn_FR', (1, .5)), 'SequenceHorn': ('Horn_FR', (0, .5))}
    if train == 'F40PH':
        return {'HornHigh': ('Horn', (1, 0)), 'SequenceHorn': ('Horn', (-1, 0))}

    return {}
