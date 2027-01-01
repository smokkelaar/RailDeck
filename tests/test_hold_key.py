"""Game keys that must stay down while the deck key is held. No real input."""
from unittest import TestCase
from unittest.mock import Mock, call, patch
import time

import cab
import windows_io
from controller import Control
from profiles import CATALOG


class HeldKeys(TestCase):
    def setUp(self):
        self.sim=Mock(snapshot={'_id':'seat','speed':0.},profile={'icm':False,'short':'BR 294'},springs=set())
        self.sim.valid.return_value=True
        self.sim.read.return_value=0.
        self.down=self.start('controller.key_down',side_effect=lambda b:b.split('+'))
        self.up=self.start('controller.key_up')
        self.tap=self.start('controller.tap',return_value=True)
        self.focus=self.start('controller.active_game',return_value=True)
        self.ctrl=Control(self.sim,Mock())
        self.addCleanup(self.ctrl.close)

    def start(self,name,**kw):
        p=patch(name,**kw)
        self.addCleanup(p.stop)
        return p.start()

    def wait(self,check):
        end=time.monotonic()+2
        while not check() and time.monotonic()<end:time.sleep(.01)
        self.assertTrue(check())

    def press(self,key='SHIFT+\\',index=3):
        self.ctrl.queue(index,('press',key))
        self.ctrl.pending.join()

    def test_key_stays_down_until_the_deck_key_is_released(self):
        self.press()
        self.down.assert_called_once_with('SHIFT+\\')
        time.sleep(.3)
        self.up.assert_not_called()
        self.ctrl.queue(3,('up',))
        self.wait(lambda:self.up.called)
        self.assertEqual(self.up.call_args_list,[call(['SHIFT','\\'])])
        self.assertFalse(self.ctrl.keys)

    def test_a_short_press_lasts_a_few_frames(self):
        start=time.monotonic()
        self.press()
        self.ctrl.queue(3,('up',))
        self.wait(lambda:self.up.called)
        self.assertGreaterEqual(time.monotonic()-start,.09)

    def test_lost_certainty_releases_without_waiting_for_the_deck(self):
        def other():self.sim.snapshot={'_id':'other seat','speed':0.}
        faults={'focus':lambda:setattr(self.focus,'return_value',False),
                'link':lambda:setattr(self.sim.valid,'return_value',False),
                'cab':other,
                'limit':lambda:self.ctrl.keys.update({3:(*self.ctrl.keys[3][:2],0,0)})}
        for name,fault in faults.items():
            with self.subTest(fault=name):
                self.sim.snapshot={'_id':'seat','speed':0.}
                self.sim.valid.return_value=self.focus.return_value=True
                self.up.reset_mock()
                self.press()
                self.assertTrue(self.ctrl.keys)
                fault()
                self.wait(lambda:self.up.called)
                self.assertFalse(self.ctrl.keys)

    def test_shift_cannot_reach_the_next_key_or_the_emergency_brake(self):
        for action in (('key',"'"),('emergency',)):
            with self.subTest(action=action):
                self.up.reset_mock()
                self.press()
                self.tap.side_effect=lambda b:self.assertTrue(self.up.called)
                self.ctrl.queue(9,action)
                self.ctrl.pending.join()
                self.up.assert_called_once()
                self.assertTrue(self.tap.called)

    def test_disconnect_and_exit_release(self):
        self.press()
        self.ctrl.queue(-1,('disconnect',))
        self.wait(lambda:self.up.called)
        self.up.reset_mock()
        self.press()
        self.ctrl.close()
        self.up.assert_called_once()

    def test_a_moving_train_refuses_the_starter_and_handbrake(self):
        self.sim.read.return_value=2.
        self.sim.snapshot['speed']=2.
        self.press()
        self.down.assert_not_called()

    def test_no_focus_sends_nothing(self):
        self.focus.return_value=False
        self.press()
        self.down.assert_not_called()
        self.focus.return_value=True
        self.down.side_effect=None
        self.down.return_value=None
        self.press()
        self.assertFalse(self.ctrl.keys)

    def test_the_pages_hold_the_handbrake_and_starter(self):
        seen=set()
        for p in CATALOG:
            if p['icm'] or p['short']=='SNG 3':continue
            for page in ('opstart','techniek'):
                for k in cab.build(page,p,{'speed':0.}):
                    if k.action and k.action[0]=='press':seen.add(k.action[1])
                    self.assertNotIn(k.action[:2],[('key',n) for n in ('Z','SHIFT+Z','\\','SHIFT+\\')])
        self.assertEqual(seen,{'Z','SHIFT+Z','\\','SHIFT+\\'})

    def test_windows_sends_down_and_up_separately(self):
        with patch.object(windows_io,'_send') as send, patch.object(windows_io,'active_game',return_value=True), \
                patch.object(windows_io.user,'GetAsyncKeyState',return_value=0):
            names=windows_io.key_down('SHIFT+Z')
            self.assertEqual(send.call_args_list,[call(['SHIFT','Z'],False)])
            windows_io.key_up(names)
            self.assertEqual(send.call_args_list[-1],call(['Z','SHIFT'],True))
