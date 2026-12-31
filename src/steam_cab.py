"""Stanier 8F auxiliary controls. Each key requests exactly one absolute position."""
from math import isfinite


_ACTOR = 'RVM_TTC_8F_Engine_C'
_ENDS = (0., 1.)
_VALVE = tuple(i / 10 for i in range(11))
_DAMPER = (0., .25, .5, .75, 1.)
_TOGGLES = (('CylinderCocks', 'Cilinders', 'fan'), ('FireboxDoor', 'Vuurdeur', 'bulb'))
_PAIRS = {
    'opstart': (('SteamEjector_Small', 'Ejector kl.'), ('SteamEjector_Large', 'Ejector gr.'),
                ('Damper_F', 'Klep voor'), ('Damper_B', 'Klep achter')),
    'techniek': (('SteamInjector_Live', 'Stoom vers'), ('SteamInjector_Exhaust', 'Stoom uitl.'),
                 ('WaterInjector_Live', 'Water vers'), ('WaterInjector_Exhaust', 'Water uitl.')),
}
_LEVELS = {role: _ENDS for role, _, _ in _TOGGLES}
_LEVELS['Blower'] = _VALVE
for _pairs in _PAIRS.values():
    for _role, _ in _pairs:
        _LEVELS[_role] = _DAMPER if _role.startswith('Damper_') else _VALVE
ROLES = frozenset(_LEVELS)


def _matches(actor, cab):
    if __package__:
        from .handles import _actor_name
    else:
        from handles import _actor_name
    return _actor_name(actor) == _ACTOR and cab in ('', 'F', 'B')


def for_cab(actor, cab):
    """Candidates only. The simulator confirms a writable InputValue per role."""
    if not _matches(actor, cab):
        return {}
    return {role: (role, stops) for role, stops in _LEVELS.items()}


def _number(value):
    return type(value) in (float, int) and 0 <= value <= 1 and isfinite(value)


def wheel(value):
    """Mechanical output in signed percentage points, independent of HUD direction."""
    if type(value) in (float,int) and -75.01<=value<=75.01:
        return value


def wheel_target(value,delta):
    if wheel(value) is None or delta not in (-1,1):
        return None
    step=round(value/5)+delta
    if -15<=step<=15 and not (abs(value)>=.5 and value*step<0):
        return step/15


def wheel_keys(d):
    from layout import Key
    value=wheel(d.get('SteamWheel'))
    def command(goal):
        # Practice mode uses 0 / .5 / 1 for reverse, neutral and forward.
        return ('set','Reverser',(goal+1)/2 if d.get('demo') else goal)
    def button(label,icon,goal):
        selected=value is not None and (abs(value)<.5 if not goal else value*goal>0 and abs(value)>=.5)
        return Key(label,icon,'green',command(goal),
                   f'{abs(value):.0f}%' if selected else '',selected)
    keys=[button('Vooruit','up',1),button('Neutraal','minus',0),button('Achteruit','down',-1)]
    for delta,icon in ((-1,'minus'),(1,'plus')):
        goal=wheel_target(value,delta)
        keys.append(Key('Richting',icon,'cyan' if goal is not None else 'gray',
                        command(goal) if goal is not None else (),
                        f'{goal*75:+.0f}%' if goal is not None else ''))
    return keys


def _position(d, role):
    seat = d.get('_id')
    if (not isinstance(role, str) or role not in ROLES or d.get('demo')
            or not isinstance(seat, (tuple, list))
            or len(seat) != 4 or seat[1] != d.get('class') or seat[2] in ('', None)
            or (d.get('_profile') or {}).get('short') != '8F TTC'
            or not _matches(seat[1], seat[3])
            # TSW 7 lists the blower as bLower. Node names ignore case.
            or str((d.get('_nodes') or {}).get(role)).casefold() != role.casefold()
            or (d.get('_special') or {}).get(role) != _LEVELS[role]):
        return None
    value = d.get(role)
    # The automatic fireman can leave the firebox door between open and closed.
    if _number(value) and (_LEVELS[role] == _VALVE or role == 'FireboxDoor' or
                           any(abs(value - v) < .001 for v in _LEVELS[role])):
        return value


def _next(role, value, delta):
    # A hand-operated continuous valve can sit between two deck positions.
    stops = _LEVELS[role]
    return next((v for v in (stops if delta > 0 else reversed(stops))
                 if (v - value) * delta >= .001), None)


def valid_position(d, role, goal, actual):
    """Compare the displayed position with a fresh read before an individual set."""
    value = _position(d, role)
    return (value is not None and _number(actual) and _number(goal)
            and abs(value - actual) < .001
            and any(goal == _next(role, value, step) == _next(role, actual, step)
                    for step in (-1, 1)))


def keys(page, d):
    """Slots 8 through 19 only. Unconfirmed roles have no fallback action."""
    return _panel(page, lambda role: _position(d, role))


def practice_keys(page, d):
    """Use local practice values without constructing an artificial live cab."""
    def local(role):
        if d.get('demo') and _number(d.get(role)):
            return d[role]
    return _panel(page, local)


def _panel(page, position):
    from layout import Key
    if page not in _PAIRS:
        return [Key('')] * 12
    result = []
    for role, label, icon in _TOGGLES:
        value = position(role)
        if value is None:
            result.append(Key(''))
            continue
        opened = value > .5
        result.append(Key(label, icon, 'yellow', ('set', role, 0. if opened else 1.),
                          f'{value:.0%}', opened))
    for role, label in (('Blower', 'Blazer'), *_PAIRS[page]):
        value = position(role)
        for delta, icon in ((-1, 'minus'), (1, 'plus')):
            if value is None:
                result.append(Key(''))
                continue
            goal = _next(role, value, delta)
            tone = 'cyan' if role.startswith('Water') else 'orange'
            result.append(Key(label, icon, tone if goal is not None else 'gray',
                              ('set', role, goal) if goal is not None else (), f'{value:.0%}'))
    return result
