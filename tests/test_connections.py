"""Only back-to-back reads from one cab may reuse a TSW HTTP connection."""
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

    def test_all_writes_use_fresh_connections(self):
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
