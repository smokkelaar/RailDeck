"""One local read sequence, at most one final command and no cross-cab reuse."""
from concurrent.futures import ThreadPoolExecutor
from unittest import TestCase
from unittest.mock import patch, Mock

from simulator import Sim, SimError


class Sockets(TestCase):
    def setUp(self):
        self.opened=[]
        def connect(host,port,timeout):
            self.assertEqual((host,port),('127.0.0.1',31270))
            c=Mock()
            c.getresponse.return_value=Mock(status=200,will_close=False)
            c.getresponse.return_value.read.return_value=b'{"Values":{}}'
            self.opened.append(c)
            return c
        self.clock=self.enterContext(patch('simulator.time.monotonic',return_value=1.))
        self.enterContext(patch('simulator.key_path',return_value=Mock()))
        self.enterContext(patch('simulator.http.client.HTTPConnection',side_effect=connect))
        self.s=Sim()
        self.s.identity=(1,'cab','1','F')
        self.addCleanup(self.s.close)

    def test_adjacent_reads_set_the_current_socket_timeout(self):
        self.s.request('get/A')
        self.clock.return_value+=.003
        self.s.request('list/B',timeout=.25)
        self.s.request('subscription?Subscription=1',timeout=.45)
        self.assertEqual(len(self.opened),1)
        c=self.opened[0]
        self.assertEqual(c.request.call_count,3)
        c.sock.settimeout.assert_called_with(.45)
        self.s.close()
        c.close.assert_called_once()

    def test_do_not_carry_connections_across_a_pause_or_cab_change(self):
        self.s.request('get/A')
        self.clock.return_value+=.045
        self.s.request('get/B')
        self.s.identity=(2,'cab','2','F')
        self.s.request('get/B')
        self.assertEqual(len(self.opened),3)
        for c in self.opened[:2]:
            c.close.assert_called_once()

    def test_one_immediate_cab_command_can_use_a_read_socket_then_closes_it(self):
        self.s.snapshot={'_id':self.s.identity}
        route='set/CurrentDrivableActor/Throttle.InputValue?Value=0.2000000'
        self.s.request('get/CurrentDrivableActor/Throttle.InputValue')
        self.s.request(route,'PATCH')
        c,=self.opened
        self.assertEqual(c.request.call_count,2)
        self.assertEqual(c.request.call_args.kwargs['headers']['Connection'],'close')
        c.close.assert_called_once()
        self.s.request(route,'PATCH')
        self.assertEqual(len(self.opened),2)

    def test_failed_command_does_not_repeat_or_retain_connection(self):
        self.s.snapshot={'_id':self.s.identity}
        self.s.request('get/CurrentDrivableActor/Throttle.InputValue')
        c,=self.opened
        c.getresponse.side_effect=ConnectionAbortedError()
        with self.assertRaises(SimError):
            self.s.request('set/CurrentDrivableActor/Throttle.InputValue?Value=0.3000000','PATCH')
        self.assertEqual(len(self.opened),1)
        self.assertEqual(c.request.call_count,2)
        c.close.assert_called_once()
        self.s.request('get/A')
        self.assertEqual(len(self.opened),2)

    def test_momentary_button_cannot_share_press_and_release_on_one_socket(self):
        self.s.snapshot={'_id':self.s.identity}
        self.s.request('get/CurrentDrivableActor/Bell.Interacting')
        path='set/CurrentDrivableActor/Bell.Interacting?Value='
        self.s.request(path+'1','PATCH')
        self.s.request(path+'0','PATCH')
        self.assertEqual([x.request.call_count for x in self.opened],[2,1])
        for c in self.opened:c.close.assert_called_once()

    def test_stale_snapshot_or_idle_period_requires_fresh_connection(self):
        for stale,pause,prop in ((True,0,'InputValue'),(False,.045,'InputValue'),(False,.045,'Interacting')):
            self.opened.clear()
            self.s.snapshot={} if stale else {'_id':self.s.identity}
            self.s.request('get/A')
            self.clock.return_value+=pause
            self.s.request('set/CurrentDrivableActor/Bell.'+prop+'?Value=1','PATCH')
            self.assertEqual(len(self.opened),2)
            for c in self.opened:c.close.assert_called_once()

    def test_unrelated_writes_use_fresh_connections(self):
        for verb in ('PATCH','POST','DELETE'):
            self.opened.clear()
            self.s.request('get/A')
            self.s.request('set/B',verb)
            self.s.request('get/C')
            self.assertEqual(len(self.opened),3)
            c=self.opened[1]
            self.assertEqual(c.request.call_args.kwargs['headers']['Connection'],'close')
            c.close.assert_called_once()
            self.s._drop_read()

    def test_server_closure_and_malformed_reply_discard_connection(self):
        self.s.request('get/A')
        self.opened[0].getresponse.return_value.will_close=True
        self.s.request('get/A')
        self.s.request('get/A')
        self.opened[1].getresponse.return_value.read.return_value=b'{'
        with self.assertRaises(SimError):
            self.s._request('get/A','GET',.45)
        self.s.request('get/A')
        self.assertEqual(len(self.opened),3)
        for c in self.opened[:2]:
            c.close.assert_called_once()

    def test_dropped_read_retries_on_a_new_socket(self):
        self.enterContext(patch('simulator.time.sleep'))
        self.s.request('get/A')
        self.opened[0].getresponse.side_effect=ConnectionAbortedError()
        self.s.request('get/B')
        self.assertEqual(len(self.opened),2)
        self.opened[0].close.assert_called_once()

    def test_same_client_keeps_readers_separate(self):
        self.s.request('get/A')
        with ThreadPoolExecutor(max_workers=1) as pool:
            pool.submit(self.s.request,'get/B').result()
            pool.submit(self.s._drop_read).result()
        self.s.request('get/C')
        self.assertEqual([x.request.call_count for x in self.opened],[2,1])
        self.opened[1].close.assert_called_once()
