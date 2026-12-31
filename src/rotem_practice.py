"""Optional Tri-Rail start-up exercise, entirely inside the practice cab."""

TRAINS = ('Rotem', 'Palm Cloud')
RESTART = ('rotem_practice',)
# Match the five live positions on Start-up. Only the three power
# switches need Cab Setup first. The brake valve can be cut in separately.
_BUTTONS = (
    ('USCutIn', 'Remkraan', 'brake'),
    ('USEngineRun', 'Motor aan', 'power'),
    ('USGenerator', 'Generator', 'bolt'),
    ('USControl', 'Pomp', 'power'),
    ('USCabSetup', 'Cabine klaar', 'key'),
)
CONTACTS = tuple(role for role, _, _ in _BUTTONS)


def ready(d):
    """Both selecting the train and pressing Ready give an immediately usable cab."""
    d.update(dict.fromkeys(CONTACTS, 1))


def missing(d):
    """Give the driver one useful next step, starting with Cab Setup."""
    for role, title, _ in reversed(_BUTTONS):
        if d.get(role) != 1:
            return title
    return ''


def _blocked(d, full):
    if not abs(d['speed']) <= .02:
        return 'Sta stil'
    if d['Throttle'] != 0:
        return 'Eerst nul'
    if d['TrainBrake'] != full:
        return 'Max. rem'
    return ''


def _wait_for(d, role):
    if role in ('USEngineRun', 'USGenerator', 'USControl') and d['USCabSetup'] != 1:
        return 'Cabine klaar'
    return ''


def keys(d, full):
    """Replace the current-page link and the five simulated start-up contacts."""
    from layout import Key

    reason = _blocked(d, full)
    result = {3: Key('Oefenen', 'reset', 'gray' if reason else 'purple',
                     () if reason else RESTART, reason or 'Opstart')}
    for slot, (role, title, icon) in enumerate(_BUTTONS, 9):
        on = d[role] == 1
        wait = _wait_for(d, role) or reason or ('Neutraal' if d['Reverser'] != .5 else '')
        if on:
            result[slot] = Key(title, icon, 'green', (), 'Aan', True)
        elif wait:
            result[slot] = Key(title, icon, 'gray', (), wait)
        else:
            result[slot] = Key(title, icon, 'yellow', ('set', role, 1), 'Uit')
    return result


def press(d, action, full):
    """Accept only a deliberate restart or a one-way contact activation."""
    reason = _blocked(d, full)
    if reason:
        return reason
    if action == RESTART:
        d.update(dict.fromkeys(CONTACTS, 0), Reverser=.5)
        return ''
    if len(action) != 3 or action[0] != 'set' or action[1] not in CONTACTS or action[2] != 1:
        return 'Controleer'
    role = action[1]
    if d[role] == 1:
        return ''
    if d['Reverser'] != .5:
        return 'Neutraal'
    wait = _wait_for(d, role)
    if wait:
        return wait
    d[role] = 1
    return ''


def interlock(d, name, value, full):
    """Keep the neutral brake hold across deck, keyboard and lever actions."""
    if ((name == 'Reverser' and value != .5) or (name == 'Throttle' and value > 0)
            or (name == 'TrainBrake' and value < full)):
        return missing(d)
    return ''
