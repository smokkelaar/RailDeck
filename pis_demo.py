"""Offline oefenscherm voor de bestemmingen van twee gekoppelde SNG-stellen."""

# Oefenlijst in schermvolgorde. Vier rijen van zes bij een leeg zoekveld.
_STATIONS = (
    'Groningen', 'Groningen Europapark', 'Haren', 'Beilen', 'Hoogeveen', 'Meppel',
    'Zutphen', 'Zwolle', 'Deventer', 'Leeuwarden', 'Rotterdam Centraal', 'Utrecht Centraal',
    'Arnhem Velperpoort', 'Arnhem Presikhaaf', 'Arnhem Centraal', 'Almelo',
    'Amersfoort Centraal', 'Amersfoort Schothorst', 'Amersfoort Vathorst', 'Amsterdam Zuid',
    'Almere Centrum', 'Alkmaar', 'Amsterdam Centraal', 'Assen',
)
_SERVICE = ('Groningen', 'Groningen')


class PracticePIS:
    """Een lege handmatige bestemming betekent dat het stel de dienst volgt."""

    def __init__(self):
        self._selected = set()
        self._manual = [None, None]
        self._edit = False
        self._query = ''

    def _choices(self):
        if not self._edit:
            return ()
        return tuple(station for station in _STATIONS
                     if station.upper().replace(' ', '').startswith(self._query))

    def snapshot(self) -> dict:
        return dict(pis_screen=True, pis_cursor=True, pis_edit=self._edit,
                    pis_selected=tuple(sorted(self._selected)),
                    pis_manual=self._manual[0] is not None,
                    pis_units=tuple(value or dest for value, dest in zip(self._manual, _SERVICE)),
                    pis_query=self._query, pis_choices=self._choices())

    def _apply(self, destination):
        for unit in self._selected:
            self._manual[unit - 1] = destination
        self._edit = False
        self._query = ''
        return 'Automatisch' if destination is None else destination

    def press(self, target: str) -> str:
        if target == 'unit3':
            return 'Geen derde stel'
        if not self._edit:
            if target in ('unit1', 'unit2'):
                unit = int(target[-1])
                self._selected.symmetric_difference_update({unit})
                return f'Stel {unit} gekozen' if unit in self._selected else f'Stel {unit} uit selectie'
            if target in ('edit', 'restore'):
                if not self._selected:
                    return 'Kies een stel'
                if target == 'restore':
                    return self._apply(None)
                self._edit = True
                return 'Kies bestemming'
            return 'Kies Wijzigen'

        if target == 'close':
            self._edit = False
            self._query = ''
            return 'Geannuleerd'
        if target == 'blank':
            return self._apply('Niet instappen')
        if target.startswith('result:'):
            for index, station in enumerate(self._choices(), 1):
                if target == f'result:{index}':
                    return self._apply(station)
            return 'Geen bestemming'
        if target == 'backspace':
            self._query = self._query[:-1]
        elif target.startswith('letter:') and len(target) == 8 and 'A' <= target[-1] <= 'Z':
            self._query += target[-1]
        else:
            return 'Kies bestemming'
        if not self._choices():
            return 'Geen treffers'
        return self._query or 'Kies bestemming'
