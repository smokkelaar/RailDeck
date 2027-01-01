"""Find current cab controls without selecting a page or operating the train."""
from dataclasses import dataclass, field
from functools import lru_cache
import re
import unicodedata

import cab
import i18n
from layout import Key


@dataclass(frozen=True)
class Entry:
    page: str
    index: int
    key: Key
    page_label: str
    label: str
    detail: str
    _titles: tuple = field(repr=False, compare=False)
    _text: str = field(repr=False, compare=False)
    sheet: int = 0


_EXCLUDE = {'deck', 'fleet', 'lang', 'pis_letters', 'pis_results'}
_APP = {'auto', 'fleet', 'pick', 'region', 'config', 'bright', 'launch', 'language', 'exit', 'pis'}
_DIRECTION = {'Reverser', 'TubeDirection', 'W', 'S'}
_SIGNS = str.maketrans('−–—', '---')


@lru_cache(maxsize=2048)
def _fold(text):
    text = unicodedata.normalize('NFKD', text.casefold().translate(_SIGNS))
    return ' '.join(''.join(c for c in text if not unicodedata.combining(c)).split())


def _display(text):
    return ' '.join(str(i18n.tr(text)).split())


@lru_cache(maxsize=2048)
def _english(text):
    # A read-only second language. Do not change the app's active language.
    table = i18n._tables['en']
    if text in table:
        return table[text]
    if '\n' in text:
        return ' '.join(_english(part) for part in text.splitlines())
    base, space, suffix = text.rpartition(' ')
    if space and (suffix in ('+', '–', '−', '>', '<') or suffix.isdigit()):
        return table.get(base, base) + space + suffix
    return text


def _aliases(key):
    """Names people use when the tile has room for only a short caption."""
    op, *args = key.action
    name = args[0] if args else ''
    if name in _DIRECTION or op == 'arrow' or key.label.startswith('Richting'):
        yield 'rijrichting richting reverser direction'
    if name in ('MasterKey', 'TubeKey', 'ArrowPlug') or key.label == 'Sleutel':
        yield 'hoofdsleutel master key'
    if name in ('ParkApply', 'ParkRelease', 'HandbrakeController') or key.label.startswith(('Handrem','Parkeerrem')):
        yield 'parkeerrem handrem parking brake handbrake'
    if name != 'FireboxDoor' and (key.icon in ('light', 'bulb', 'tail', 'beamL', 'beamR')
                                 or op in ('lights', 'night')):
        yield 'licht verlichting lamp lighting lights'
    if name in ('CabLight', 'L') or key.label == 'Cabine\nlicht':
        yield 'cabinelicht cabineverlichting cab light'
    if key.label in ('Reizigers', 'Treinlicht') or name == 'TrainLights':
        yield 'reizigersverlichting treinverlichting passenger lights'
    if key.icon == 'wiper':
        yield 'ruitenwissers wipers'
    if key.icon == 'horn':
        yield 'tyfoon claxon hoorn horn'
    if key.icon in ('doorL', 'doorR') or op == 'door_scan':
        yield 'deur deuren doors'
    if key.icon == 'pantograph':
        yield 'stroomafnemer pantograaf pantograph'
    if name == 'ContactSignaller' or key.label in ('Seinpost', 'Treindienst'):
        yield 'treindienstleider seinpost signaller dispatcher'
    if key.icon in ('plus', 'brake+'):
        yield '+ meer verhogen increase'
    if key.icon in ('minus', 'brake-') and name not in _DIRECTION:
        yield '- minder verlagen decrease'


def _rank(slot):
    page, index, key = slot
    if key.action[0] == 'page':
        return (page != 'menu', key.label != cab.PAGES[key.action[1]])
    # The common driving row has a stable location even on a different page.
    return (page != 'rijden', index < 24)


def _entry(slots, profile, data):
    page, index, key = min(slots, key=_rank)
    op, *args = key.action
    titles = set()
    words = [op, op.replace('_', ' '), page]
    if key.action == ('emergency',) and not profile['icm'] and not data.get('demo'):
        titles.add('BACKSPACE')
    for location, pos, other in slots:
        if op == 'page' and other.detail in ('km/h', 'Limiet'):
            continue
        if location == 'licht' and 8 <= pos < 24:
            words.append('licht verlichting lighting')
        titles.update((other.label, _display(other.label), _english(other.label)))
        words.extend(_aliases(other))
    if args and isinstance(args[0], str):
        name = args[0]
        if op == 'key':
            titles.add(name)
        else:
            words.extend((name, re.sub(r'(?<=[a-z])(?=[A-Z])', ' ', name),
                          data.get('_nodes', {}).get(name, '')))
    for text in (cab.PAGES[page], str(key.detail)):
        words.extend((text, _display(text), _english(text)))
    titles = tuple(sorted({_fold(t) for t in titles if t}))
    text = '\n'.join((*titles, *(_fold(w) for w in words if w)))
    return Entry(page, index, key, _display(cab.PAGES[page]), _display(key.label),
                 _display(key.detail), titles, text)


def entries(p, d, status='Offline', level=65):
    """Index the current menu graph once. No game, USB or GUI interaction."""
    if not p or not d:
        return []
    pages = ['menu']
    actions = {}
    for page in pages:
        for i, key in enumerate(cab.build(page, p, d, status, level)):
            if not key.action or key.action[0] in _APP:
                continue
            if key.action[0] == 'page':
                dest = key.action[1]
                if dest == 'menu' or dest in _EXCLUDE or dest not in cab.PAGES:
                    continue
                # The destination screen is an entry point, never index its input.
                if dest != 'pis' and dest not in pages:
                    pages.append(dest)
            actions.setdefault(key.action, []).append((page, i, key))
    result = [_entry(slots, p, d) for slots in actions.values()]
    order = {page: n for n, page in enumerate(pages)}
    return sorted(result, key=lambda e: (order[e.page], e.index))


def search(items, query):
    """All words must occur. Prefer exact labels and shortcuts, then prefixes."""
    term = _fold(query or '')
    if not term:
        return list(items)
    words = term.split()
    found = [e for e in items if all(w in e._text for w in words)]
    return sorted(found, key=lambda e: (term not in e._titles,
                                       not any(t.startswith(term) for t in e._titles),
                                       term not in e._text))
