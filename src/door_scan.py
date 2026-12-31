"""On-demand passenger door readings. Formation indices do not imply cab sides."""
import threading
import time


_PREFIX = {
    'GWR 150/2': 'PassengerDoor_', 'TfW 150/2': 'PassengerDoor_',
    '153 PRM': 'Door_Passenger_', '153 Lite': 'Door_Passenger_',
    '802 ×5': 'PassengerDoor_', '802 ×9': 'PassengerDoor_',
}
_LIMIT = 16
_INTERVAL = .13


def _blank(identity=None, error=''):
    return dict(identity=identity, timestamp=0., length=0, drivable=None,
                indices=(), counts=(), extra=0, done=0, running=False, error=error)


class _Stopped(Exception):
    pass


class DoorScan:
    """One lazy worker. All network calls run outside the condition lock."""

    def __init__(self, sim):
        self.sim = sim
        self._wake = threading.Condition()
        self._worker = self._job = None
        self._closed = False
        self._next = 0.
        self._data = _blank()

    def _problem(self, identity):
        sim = self.sim
        d = sim.snapshot
        if (not identity or identity != sim.identity or identity != d.get('_id')
                or d.get('demo') or not sim.online or sim.stop.is_set()
                or not sim.valid() or sim.profile.get('short') not in _PREFIX):
            return 'Geen cabine'
        if type(d.get('speed')) not in (int, float) or not abs(d['speed']) < .08:
            return 'Sta stil'
        return ''

    def start(self):
        """Return False if unavailable or already scanning. Never queue a repeat."""
        with self._wake:
            if self._closed or self._job is not None:
                return False
            identity = self.sim.identity
            prefix = _PREFIX.get(self.sim.profile.get('short'))
            error = self._problem(identity) if prefix else 'Geen cabine'
            self._data = _blank(identity, error)
            if error:
                return False
            self._job = (identity, prefix)
            self._data.update(running=True, timestamp=time.monotonic())
            if self._worker is None:
                self._worker = threading.Thread(target=self._run, name='DoorScan', daemon=True)
                self._worker.start()
            self._wake.notify()
            return True

    def cancel(self):
        with self._wake:
            self._job = None
            self._data = _blank()
            self._wake.notify()

    def close(self):
        """Invalidate an in-flight reply without waiting on the UI thread."""
        with self._wake:
            self._closed = True
            self.cancel()

    def state(self):
        """Indices and drivable are zero-based. None means unknown, never closed."""
        with self._wake:
            if self._data['running'] or self._data['indices']:
                identity = self._data['identity']
                if error := self._problem(identity):
                    self._job = None
                    self._data = _blank(identity, error)
                    self._wake.notify()
            return self._data.copy()

    def _check(self, job):
        if self._job is not job:
            raise _Stopped()
        if error := self._problem(job[0]):
            raise _Stopped(error)
        if job[1] != _PREFIX.get(self.sim.profile.get('short')):
            raise _Stopped('Geen cabine')

    def _get(self, job, suffix, field):
        with self._wake:
            while True:
                self._check(job)
                delay = self._next - time.monotonic()
                if delay <= 0:
                    break
                self._wake.wait(delay)
            self._next = time.monotonic() + _INTERVAL
        try:
            response = self.sim.request('get/CurrentFormation' + suffix, timeout=.45)
        except Exception as exc:
            # A missing door on one vehicle does not exclude other vehicles.
            if field != 'InputValue' or 'not found' not in str(exc).lower():
                raise
            response = {}
        with self._wake:
            self._check(job)
        values = response.get('Values') if isinstance(response, dict) else None
        return values.get(field) if isinstance(values, dict) else None

    def _scan(self, job):
        length = self._get(job, '.FormationLength', 'FormationLength')
        if type(length) is not int or length < 1:
            raise _Stopped('Controleer')
        driver = self._get(job, '.DrivableIndex', 'DrivableIndex')
        if type(driver) is not int or not 0 <= driver < length:
            raise _Stopped('Controleer')
        # Read the driver's car and the last car first, display in formation order.
        priority = (driver, length - 1, *range(min(_LIMIT, length)))
        order = tuple(dict.fromkeys(priority))[:_LIMIT]
        indices = tuple(sorted(order))
        counts = [None] * len(indices)
        with self._wake:
            self._check(job)
            self._data.update(length=length, drivable=driver, extra=length-len(indices),
                              indices=indices, counts=tuple(counts))
        for done, car in enumerate(order, 1):
            doors = [self._get(job, f'/{car}/{job[1]}{end}.InputValue', 'InputValue')
                     for end in ('FL', 'BL', 'FR', 'BR')]
            if all(type(x) in (int, float) and x in (0, 1) for x in doors):
                counts[indices.index(car)] = int(sum(doors))
            with self._wake:
                self._check(job)
                self._data.update(counts=tuple(counts), done=done, timestamp=time.monotonic())
        return 'Controleer' if None in counts else ''

    def _run(self):
        while True:
            with self._wake:
                self._wake.wait_for(lambda: self._closed or self._job is not None)
                if self._closed:
                    return
                job = self._job
            try:
                error = self._scan(job)
            except _Stopped as exc:
                error = str(exc)
            except Exception:
                error = 'Controleer'
            with self._wake:
                if self._job is job:
                    self._job = None
                    if error in ('Geen cabine', 'Sta stil'):
                        self._data = _blank(job[0], error)
                    self._data.update(running=False, error=error, timestamp=time.monotonic())
