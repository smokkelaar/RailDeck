"""Passively inspect simulated formation replies without starting TSW."""
import threading
import time
import unittest
from unittest.mock import patch

from door_scan import DoorScan


class Formation:
    def __init__(self, train='802 ×5', length=10, driver=0):
        self.profile = {'short': train}
        self.identity = (1, 'class', 'vehicle', 'F')
        self.snapshot = {'_id': self.identity, 'speed': 0.}
        self.online = self.fresh = True
        self.stop = threading.Event()
        self.length, self.driver = length, driver
        self.doors = {}
        self.calls = []
        self.on_request = None

    def valid(self):
        return self.fresh

    def request(self, route, *, timeout):
        self.calls.append((route, timeout, time.monotonic(), threading.current_thread()))
        if self.on_request:
            self.on_request(route)
        if route == 'get/CurrentFormation.FormationLength':
            return {'Values': {'FormationLength': self.length}}
        if route == 'get/CurrentFormation.DrivableIndex':
            return {'Values': {'DrivableIndex': self.driver}}
        value = self.doors.get(route, 0)
        if isinstance(value, Exception):
            raise value
        return {'Values': {'InputValue': value}}


def door(car, end, prefix='PassengerDoor_'):
    return f'get/CurrentFormation/{car}/{prefix}{end}.InputValue'


class DoorScanTests(unittest.TestCase):
    def scanner(self, sim, fast=True):
        if fast:
            self.enterContext(patch('door_scan._INTERVAL', 0.))
        scan = DoorScan(sim)
        self.addCleanup(scan.close)
        return scan

    def finish(self, scan):
        deadline = time.monotonic() + 3.
        while scan.state()['running']:
            self.assertLess(time.monotonic(), deadline)
            time.sleep(.002)
        return scan.state()

    def test_coupled_802_reads_last_car_second(self):
        sim = Formation(driver=3)
        sim.doors[door(9, 'BR')] = 1
        scan = self.scanner(sim)
        self.assertFalse(scan.state()['running'])
        self.assertEqual(sim.calls, [])
        self.assertTrue(scan.start())
        state = self.finish(scan)
        self.assertEqual(state['identity'], sim.identity)
        self.assertEqual(state['drivable'], 3)
        self.assertEqual(state['indices'], tuple(range(10)))
        self.assertEqual(state['counts'], (0,)*9 + (1,))
        self.assertEqual((state['length'], state['done'], state['extra']), (10, 10, 0))
        self.assertFalse(state['error'])
        self.assertGreater(state['timestamp'], 0)
        expected = [door(n, end) for n in (3, 9, 0, 1, 2, 4, 5, 6, 7, 8)
                    for end in ('FL', 'BL', 'FR', 'BR')]
        self.assertEqual([r for r, *_ in sim.calls[2:]], expected)
        self.assertTrue(all(t == .45 and r.startswith('get/') for r, t, *_ in sim.calls))
        state['counts'] = ()
        self.assertEqual(scan.state()['counts'][-1], 1)

    def test_prefixes_and_unknowns(self):
        for train in ('GWR 150/2', 'TfW 150/2', '153 PRM', '153 Lite', '802 ×9'):
            with self.subTest(train=train):
                sim = Formation(train, 6)
                prefix = 'Door_Passenger_' if train.startswith('153') else 'PassengerDoor_'
                for i, bad in enumerate((None, .5, False, '0', RuntimeError('Node not found'))):
                    sim.doors[door(i, 'BL', prefix)] = bad
                for end in ('FL', 'BR', 'FR'):
                    sim.doors[door(5, end, prefix)] = 1.
                scan = self.scanner(sim)
                self.assertTrue(scan.start())
                state = self.finish(scan)
                self.assertEqual(state['counts'], (None,)*5 + (3,))
                self.assertEqual(state['error'], 'Controleer')

    def test_long_formation_includes_driver_and_last(self):
        sim = Formation(length=23, driver=21)
        scan = self.scanner(sim)
        self.assertTrue(scan.start())
        state = self.finish(scan)
        self.assertEqual((state['length'], state['extra'], state['done']), (23, 7, 16))
        self.assertEqual(state['indices'], (*range(14), 21, 22))
        self.assertEqual(len(sim.calls), 66)

    def test_unavailable_never_calls_api(self):
        for field, value in (('speed', -.2), ('speed', None), ('speed', False),
                             ('speed', float('nan')), ('demo', True), ('_id', None)):
            sim = Formation()
            sim.snapshot[field] = value
            self.assertFalse(self.scanner(sim).start())
            self.assertFalse(sim.calls)
        self.assertFalse(self.scanner(Formation('SNG 3')).start())

    def test_bad_metadata_or_connection_failure_aborts(self):
        for length, driver in ((0, 0), (None, 0), (True, 0), (2, -1), (2, 2)):
            sim = Formation(length=length, driver=driver)
            scan = self.scanner(sim)
            scan.start()
            self.assertEqual(self.finish(scan)['error'], 'Controleer')
            self.assertLessEqual(len(sim.calls), 2)

        def disconnected(route):
            raise TimeoutError('Offline')

        sim.on_request = disconnected
        sim.calls.clear()
        self.assertTrue(scan.start())
        self.assertEqual(self.finish(scan)['error'], 'Controleer')
        self.assertEqual(len(sim.calls), 1)

    def test_changed_cab_motion_or_stale_connection_drops_reply(self):
        for change in (lambda s: setattr(s, 'identity', (2, 'class', 'other', 'B')),
                       lambda s: s.snapshot.update(speed=.1), lambda s: s.stop.set(),
                       lambda s: setattr(s, 'online', False), lambda s: setattr(s, 'fresh', False)):
            sim = Formation()
            sim.on_request = lambda r: change(sim) if r == door(0, 'BR') else None
            scan = self.scanner(sim)
            self.assertTrue(scan.start())
            state = self.finish(scan)
            self.assertTrue(state['error'])
            self.assertFalse(state['counts'])
            self.assertEqual(len(sim.calls), 6)

    def test_cancel_discards_old_result_and_serializes_new_scan(self):
        entered, resume = threading.Event(), threading.Event()
        sim = Formation(length=1)
        def block(route):
            if len(sim.calls) == 1:
                entered.set()
                resume.wait(2)
        sim.on_request = block
        scan = self.scanner(sim)
        self.assertTrue(scan.start())
        self.assertTrue(entered.wait(1))
        self.assertFalse(scan.start())
        scan.cancel()
        self.assertFalse(scan.state()['running'])
        self.assertTrue(scan.start())
        self.assertEqual(len(sim.calls), 1)
        resume.set()
        self.assertEqual(self.finish(scan)['counts'], (0,))
        self.assertEqual(len(sim.calls), 7)
        self.assertEqual(len({t for *_, t in sim.calls}), 1)
        self.assertIsNot(sim.calls[0][-1], threading.current_thread())
        scan.close()
        self.assertFalse(scan.start())
        self.assertFalse(scan.state()['counts'])

    def test_rate_limit_and_single_pass(self):
        sim = Formation(length=1)
        scan = self.scanner(sim, fast=False)
        self.assertTrue(scan.start())
        self.finish(scan)
        time.sleep(.15)
        times = [stamp for _, _, stamp, _ in sim.calls]
        self.assertEqual(len(times), 6)
        self.assertTrue(all(b-a >= .12 for a, b in zip(times, times[1:])))
