"""Special controls for selected German desks. Values are calibrated InputValue.

Only the 143 speed selector is an absolute power-axis control. The other
controllers need named positions or spring returns. Keep these out of the
ordinary throttle, combined and brake axes.
"""
from math import isfinite


_143_DLG = 'RVM_DLG_DB_BR143_C'
_143_DRA = 'RVM_DRA_DB_BR143_C'
_111 = 'RVM_MKN_DB_BR111_C'
_294 = 'RVM_DLG_DB_BR294_C'
_363 = ('RVM_DLG_DBB_BR363_C', 'RVM_DRA_DBB_BR363_C')
_ON = {_143_DLG: .075, _143_DRA: .1}
_TAP = 'TapChanger'
_PBC = 'PBC294'
_PANEL = 'Panel294'
_CHOICE = 'Choice294'
_AIR = 'Air294'
_START = 'Start294'
_RESET = 'Reset294'
_VALVE = 'Valve363'
_POWER = 'Power363'
_WAY = 'Reverser363'
_SEAT = 'Panel363'
_LOCO = 'Loco363'


def _actor(actor):
    from handles import _actor_name
    return _actor_name(actor)


def _near(value, goal):
    return type(value) in (float, int) and isfinite(value) and abs(value-goal) < .008


def for_cab(actor, cab):
    """Extra roles to merge into handles.for_cab, preserving the train brake."""
    on = _ON.get(_actor(actor))
    if on is None or cab not in ('F', 'B'):
        return {}
    # Off, enabled at zero, then 10 km/h steps to 120. Five km/h would
    # still be in the 'on' band on one of the versions.
    stops = (0., on, *(round(on + (1-on)*i/12, 7) for i in range(1, 13)))
    stem = 'SpeedSelector_' if on == .075 else 'CruiseControl_'
    return {'Throttle': (stem+cab, stops)}


def shunter_desk(actor, names):
    """Return (L/R, check node) only from an unambiguous list/DriverInput."""
    model = _actor(actor)
    if model == _294:
        controls = ('PBC', 'BrakeSelection', 'PanelTakeOver', 'ReverserForward', 'ReverserReverse')
    elif model in _363:
        controls = ('DriversBrakeValve', 'IndependentBrakeValve', 'Reverser')
    else:
        return '', ''
    names = set(names)
    matches = {side: [base+'_'+side for base in controls if base+'_'+side in names]
               for side in ('L', 'R')}
    for side, other in (('L', 'R'), ('R', 'L')):
        anchor = controls[0]+'_'+side
        if anchor in names and len(matches[side]) >= 2 and not matches[other]:
            return side, anchor
    return '', ''


def direction_controls(train, cab, actor=''):
    """Extra direct roles. L/R here must come from shunter_desk, never F/B."""
    model = _actor(actor)
    if cab in ('L', 'R'):
        if train == 'BR 294' and model == _294:
            return {_PBC: ('PBC_'+cab, (-1., -.5, 0., .5, 1.)),
                    _PANEL: ('PanelTakeOver_'+cab, (0, 1)),
                    _CHOICE: ('BrakeSelection_'+cab, (0., .5, 1.)),
                    _AIR: ('IndirectBrakeCutoff', (0., .5, 1.)),
                    _START: ('EngineStartSwitch', (.666, 1.)),
                    _RESET: ('TractionLockRelease_'+cab, (.5, 1.))}
        if train == 'BR 363' and model in _363:
            # Driving, lap and service application. Omit handle off and emergency.
            # The throttle is off, run down, hold, run up. Run up springs back.
            # The reverser is a spring lever and needs the desk button first.
            return {_VALVE: ('DriversBrakeValve_'+cab, (.25, .57, .73)),
                    _POWER: ('Throttle_'+cab, (0., .33, .67, 1.)),
                    _WAY: ('Reverser_'+cab, (0., .5, 1.)),
                    _SEAT: ('Changeover_'+cab, (0, 1)),
                    # Release, hold, apply. Hold keeps the pressure in the cylinder.
                    _LOCO: ('IndependentBrakeValve_'+cab, (-1., 0., 1.))}
        return {}
    if cab not in ('F', 'B'):
        return {}
    if train == 'BR 143' and model in _ON:
        levels = (-1., 0., 1.) if model == _143_DLG else (0., .5, 1.)
        key = 'ReverserHandle_'
    elif train == 'BR 111' and model == _111:
        levels = (0., .66, 1., .33)
        key = 'ReverserKey_'
    else:
        return {}
    roles = {'Reverser': ('Reverser_'+cab, levels), 'MasterKey': (key+cab, (0, 1)),
             'BrakeCutIn': ('BrakeKey_'+cab, (0, 1))}
    if model == _111:
        # Off, run down, hold, run up. Do not mix in the separate power mode.
        roles[_TAP] = ('Throttle_'+cab, (0., .2, .3, .4))
    return roles


def _available(d, role):
    if d.get('demo'):
        return ()
    identity = d.get('_id')
    if not isinstance(identity, (list, tuple)) or len(identity) != 4:
        return ()
    actor, side = identity[1], identity[3]
    if _actor(actor) != _actor(d.get('class')) or identity[2] in ('', None):
        return ()
    if role == 'Throttle':
        if d.get('_profile', {}).get('short') != 'BR 143':
            return ()
        table, group = for_cab(actor, side), '_handles'
    else:
        train = d.get('_profile', {}).get('short')
        table, group = direction_controls(train, side, actor), '_special'
    if role not in table:
        return ()
    node, stops = table[role]
    observed = d.get('_nodes', {}).get(role)
    if (d.get(group, {}).get(role) != stops or not isinstance(observed, str)
            or observed.casefold() != node.casefold() or type(d.get(role)) not in (float, int)
            or not min(stops)-.00001 <= d[role] <= max(stops)+.00001):
        return ()
    return stops


def invalid_selector(d):
    """Prevent falling back to an unlabelled percentage axis on broken feedback."""
    return (not d.get('demo') and d.get('_profile', {}).get('short') == 'BR 143'
            and 'Throttle' in d.get('_handles', {}) and not _available(d, 'Throttle'))


def power_reference(d):
    """Use for the idle check when operating keys or reversers."""
    tap = _available(d, _TAP)
    if tap:
        return _TAP, tap
    shunt = _available(d, _POWER)
    return (_POWER, shunt) if shunt else ('Throttle', d.get('_handles', {}).get('Throttle'))


def _speed_label(value, on):
    if value < .05:
        return 'Uit'
    if value < (.15 if on == .1 else .125):
        return 'Aan'
    return f'{round((value-on)*120/(1-on))} km/h'


def power_keys(d):
    """Return the three power keys for the driving strip, or None for fallback."""
    from layout import Key
    steps = _available(d, 'Throttle')
    if steps:
        value = d['Throttle']
        label = _speed_label(value, steps[1])
        return [Key('Snelheid', icon, 'green', ('step', 'Throttle', steps, delta, False), label)
                for icon, delta in (('minus', -1), ('plus', 1))] + [
                Key('Nul', 'power', 'green', ('set', 'Throttle', 0.), label, _near(value, 0.))]
    if (_available(d, _TAP) and all(any(_near(d[n], v) for v in _available(d, n))
                                   for n in ('MasterKey', 'Reverser'))):
        value = d[_TAP]
        detail = next((text for level, text in ((0., 'Uit'), (.2, '−'), (.3, 'Hold'), (.4, '+'))
                       if _near(value, level)), None)
        if detail is None:
            return None
        return [Key('Tractie', icon, 'green', ('hold', _TAP, goal, .3), detail)
                for icon, goal in (('minus', .2), ('plus', .4))] + [
                Key('Nul', 'power', 'green', ('set', _TAP, 0.), detail, _near(value, 0.))]
    if _available(d, _POWER):
        value = d[_POWER]
        detail = next((text for level, text in ((0., 'Uit'), (.33, '−'), (.67, 'Hold'), (1., '+'))
                       if _near(value, level)), None)
        if detail is None:
            return None
        return [Key('Tractie', icon, 'green', ('hold', _POWER, goal, .67), detail)
                for icon, goal in (('minus', .33), ('plus', 1.))] + [
                Key('Nul', 'power', 'green', ('set', _POWER, 0.), detail, _near(value, 0.))]
    return None


def active_stand(values):
    """The occupied seat and the unlocked control stand are independent."""
    if not isinstance(values,dict):
        return None
    left,right=values.get('LeftStand'),values.get('RightStand')
    if type(left) is not bool or type(right) is not bool or (left and right):
        return None
    return 'L' if left else 'R' if right else ''


def notch_keys(d):
    """Overrides for *standen*. The shunters retain their keyboard driving strip."""
    from layout import Key
    steps = _available(d, 'Throttle')
    if steps:
        return {8+i: Key('Snelheid', 'levers', 'green', ('set', 'Throttle', steps[j]),
                         _speed_label(steps[j], steps[1]), _near(d['Throttle'], steps[j]))
                for i,j in enumerate((0, 1, 2, 3, 5, 7, 10, 13))}
    keys = power_keys(d)
    if keys and _available(d, _POWER):
        return _notch_keys_363(d, keys)
    if keys:
        down, up, off = keys
        return {8: off, 9: down, 10: Key('Hold', 'levers', 'green', ('set', _TAP, .3), '',
                                        _near(d[_TAP], .3)), 11: up}
    if any(_near(d[_PBC], v) for v in _available(d, _PBC)):
        # Zero releases the brake AND decreases traction. Keep it explicit.
        row = {
            11: Key('Rem meer', 'brake+', 'orange', ('hold', _PBC, -1., -.5)),
            12: Key('Rem', 'brake', 'orange', ('set', _PBC, -.5), 'Hold', _near(d[_PBC], -.5)),
            13: Key('Rem los', 'brake-', 'orange', ('set', _PBC, 0.), 'P−', _near(d[_PBC], 0.)),
            14: Key('Tractie', 'levers', 'green', ('set', _PBC, .5), 'Hold', _near(d[_PBC], .5)),
            15: Key('Tractie', 'plus', 'green', ('hold', _PBC, 1., .5), '+')}
        side=d['_id'][3]
        selected=active_stand(d.get('Desk294'))
        if _available(d,_PANEL):
            row[19]=Key('Paneel','seat','green' if selected==side else 'blue',
                        ('hold',_PANEL,1,0) if selected=='' else (), side, selected==side)
        if _available(d,_CHOICE) and selected==side:
            # The spring selector has already returned to centre by the time
            # the brake selection changes. Read the resulting state instead.
            mode=d.get('BrakeMode294')
            for value,label in enumerate(('Locrem','Treinrem')):
                on=type(mode) in (float,int) and mode==value
                row[20+value]=Key(label,'brake','green' if on else 'orange',
                                  ('hold',_CHOICE,value,.5),'Aan' if on else '',on)
        if _available(d,_AIR) and selected==side:
            normal=_near(d[_AIR],.5)
            row[22]=Key('Indirect','brake','green' if normal else 'orange',
                        ('set',_AIR,.5),'Normaal',normal)
        if _available(d,_START) and selected==side:
            running=d.get('Engine294')
            row[23]=Key('Motor','power','green' if running else 'orange',
                        ('hold',_START,1,.666) if running is False else (),
                        'Aan' if running else 'Start' if running is False else '–',running is True)
        if _available(d,_RESET) and selected==side:
            can_reset=d.get('lock') is True and _near(d.get(_RESET),.5)
            row[10]=Key('Tractie','unlock','orange' if can_reset else 'gray',
                        ('hold',_RESET,1,.5) if can_reset else (),'Reset')
        return row
    return _valve_keys(d)


def _valve_keys(d):
    from layout import Key
    if _available(d, _VALVE) and any(_near(d[_VALVE], v) for v in (.25, .41, .57, .73)):
        return {19+i: Key(text, 'brake', 'orange', ('set', _VALVE, value), '', _near(d[_VALVE], value))
                for i,(text,value) in enumerate((('Rijden', .25), ('Lap', .57), ('Rem meer', .73)))}
    return {}


def direction_363(d):
    """Selected direction: -1, 0 or 1. None when the feedback is unusable."""
    info = d.get('Direction363')
    value = info.get('Direction') if isinstance(info, dict) else None
    return value if type(value) in (float, int) and value in (-1, 0, 1) else None


def _notch_keys_363(d, keys):
    from layout import Key
    down, up, off = keys
    row = {8: off, 9: down, 10: Key('Hold', 'levers', 'green', ('set', _POWER, .67), '',
                                   _near(d[_POWER], .67)), 11: up}
    if _available(d, _SEAT):
        # Every press toggles the desk. Never offer to switch it off by accident.
        on = d.get('Desk363')
        row[12] = Key('Paneel', 'seat', 'green' if on is True else 'blue',
                      ('hold', _SEAT, 1, 0) if on is False else (), d['_id'][3], on is True)
    if _available(d, _WAY):
        way = direction_363(d)
        for i, (text, icon, goal, sign) in enumerate((('Vooruit', 'up', 1., 1),
                                                      ('Achteruit', 'down', 0., -1))):
            row[13+i] = Key(text, icon, 'green', ('hold', _WAY, goal, .5), '', way == sign)
    if _available(d, _LOCO):
        for i, (text, icon, goal) in enumerate((('Locrem', 'brake-', -1.), ('Locrem', 'brake+', 1.))):
            row[22+i] = Key(text, icon, 'orange', ('hold', _LOCO, goal, 0.), '−' if goal < 0 else '+')
    return {**row, **_valve_keys(d)}


def check_action(sim, action):
    """Validate a special command immediately before dispatch. Return a short notice."""
    if len(action) < 2 or action[1] not in (_TAP, _PBC, _VALVE, _PANEL, _CHOICE, _AIR, _START, _RESET,
                                            _POWER, _WAY, _SEAT, _LOCO):
        return ''
    from simulator import SimError
    d, name = sim.snapshot, action[1]
    if (not _available(d, name) or not sim.valid() or sim.identity != d['_id']
            or name not in sim.confirmed):
        return 'Geen cabine'
    if (any(type(v) not in (float, int) for v in action[2:])
            or not any(k.action == action for k in notch_keys(d).values())):
        return 'Geen stand'
    try:
        current = sim.read(name)
        # Both shunting desks exist under the same vehicle. Read the channel
        # through DriverInput too, before acting on the vehicle-side endpoint.
        if name in (_PBC, _VALVE, _PANEL, _CHOICE, _AIR, _START, _RESET, _POWER, _WAY, _SEAT, _LOCO):
            anchor=_VALVE if name in (_VALVE, _POWER, _WAY, _SEAT, _LOCO) else _PBC
            lever=current if name==anchor else sim.read(anchor)
            if sim.cab_node!=d['_nodes'][anchor] or not _near(sim.read('at_desk'),lever):
                return 'Geen cabine'
            if anchor==_PBC:
                side=d['_id'][3]
                selected=active_stand(sim.read('Desk294'))
                if name in (_PANEL,_CHOICE,_AIR,_START,_RESET):
                    if selected!=('' if name==_PANEL else side):
                        return 'Geen cabine'
                    if not abs(sim.read('speed'))<.04:
                        return 'Sta stil'
                    if not (_near(lever,-.5) or _near(lever,0.)):
                        return 'Eerst nul'
                    if not (sim.read('hand')>=.99 or sim.read('BrakeCylinder1')>=1.):
                        return 'Rem'
                    if name==_START and (sim.read('Engine294') is not False or
                                         not _near(current,.666)):
                        return 'Controleer'
                    if name==_RESET and (sim.read('lock') is not True or
                                         not _near(current,.5)):
                        return 'Controleer'
                    if name==_AIR:
                        if not _near(sim.read('hand'),1.) or not sim.read('BrakeCylinder1')>=1.:
                            return 'Rem'
                        if not sim.read('MR')>5.:
                            return 'Controleer'
                elif selected!=side and not (selected=='' and action[2]<0):
                    return 'Paneel'
            if name in (_WAY, _SEAT):
                if not abs(sim.read('speed'))<.04:
                    return 'Sta stil'
                if _POWER not in sim.confirmed or not _near(sim.read(_POWER), 0.):
                    return 'Eerst nul'
                if name==_SEAT and not (sim.read('hand')>=.99 or sim.read('BrakeCylinder1')>=1.):
                    return 'Rem'
                if sim.read('Desk363') is not (name==_WAY):
                    return 'Paneel' if name==_WAY else 'Controleer'
            if name==_POWER and action[2]==1. and direction_363(
                    {'Direction363': sim.read('Direction363')}) not in (-1, 1):
                return 'Richting'
        if not _near(current, d[name]) and not (
                name in (_TAP, _POWER) and action == ('set', name, 0.)
                and any(_near(current, v) for v in d['_special'][name])):
            return 'Controleer'
        if name == _TAP and action[2] == .4:
            if 'MasterKey' not in sim.confirmed or not _near(sim.read('MasterKey'), 1.):
                return 'Sleutel'
            if 'Reverser' not in sim.confirmed:
                return 'Richting'
            direction = sim.read('Reverser')
            if not any(_near(direction, v) for v in (0., 1.)):
                return 'Richting'
        elif name == _PBC:
            if action[2] == 1 and not _near(current, .5):
                return 'Hold'
            if action[2] == .5 and current < 0:
                return 'Rem los'
    except (SimError, KeyError, TypeError):
        return 'Controleer'
    return '' if sim.valid() and sim.identity == d['_id'] == sim.snapshot.get('_id') else 'Geen cabine'


def cancel_hold(active, action):
    """A later explicit detent or emergency supersedes a pending spring return."""
    for index, (role, _, vehicle) in list(active.items()):
        if action[0] == 'emergency' and role in (_TAP, _POWER):
            # A release still has to take a held lever out of run-up.
            active[index] = (role, 0., vehicle)
        elif action[0] == 'set' and role in (_TAP, _PBC, _POWER) and role == action[1]:
            active.pop(index, None)
