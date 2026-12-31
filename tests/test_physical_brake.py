"""Synthetic TSC-X samples. Game feedback deliberately lags behind the commands."""
from types import SimpleNamespace
import unittest

from desk import Desk
from handles import for_cab, neutral
from profiles import CATALOG


class PhysicalBrakeTests(unittest.TestCase):
    def setUp(self):
        self.desk = Desk()
        self.sent = []
        self.busy = SimpleNamespace(unfinished_tasks=0)
        self.desk.demo = None
        self.desk.epoch = 1
        self.desk.ctrl = SimpleNamespace(pending=self.busy,
            queue=lambda index, action, epoch: self.sent.append(action))
        self.axes = {'power':['X',0,1], 'brake':['Y',0,1]}
        self.now = 0.
        self.select('SNG 3')

    def select(self, short):
        self.desk.p = next(p for p in CATALOG if p['short']==short)
        actor = self.desk.p['aliases'][0]
        steps = for_cab(actor,'F')['CombinedHandle'][1]
        self.coast = neutral(actor)
        self.desk.d = {'_id':1, 'class':actor, 'CombinedHandle':self.coast,
                       '_handles':{'CombinedHandle':steps}}
        self.desk.sim = SimpleNamespace(snapshot=self.desk.d)
        self.desk.panel.reset()
        self.sent.clear()

    def sample(self, power, brake):
        self.now += .08
        state = ('mock', {'X':power,'Y':brake}, set())
        self.desk.panel.sample(state, {'enabled':True,'axes':self.axes}, self.now)

    def test_brake_wins_until_power_returns_to_idle(self):
        for short in ('SNG 3','BR 425'):
            with self.subTest(train=short):
                self.select(short)
                self.sample(0,0)
                self.sample(.03,.03)
                for _ in range(3):
                    self.sample(.8,.8)
                self.assertEqual(len(self.sent),1)
                self.assertLess(self.sent[0][2], self.coast)
                self.desk.d['CombinedHandle'] = self.sent[0][2]
                self.sample(.9,.8)
                self.sample(.9,0)
                self.assertEqual(self.sent[-1],('set','CombinedHandle',self.coast))
                self.desk.d['CombinedHandle'] = self.coast
                self.sample(.9,0)
                self.sample(.8,0)
                self.sample(.05,0)
                self.sample(0,0)
                self.assertEqual(len(self.sent),2)
                self.sample(1,0)
                self.assertEqual(self.sent[-1],('set','CombinedHandle',1.))

    def test_drop_pending_power_before_worker_is_free(self):
        self.axes = dict(reversed(self.axes.items()))
        self.busy.unfinished_tasks = 1
        self.sample(0,0)
        self.sample(.8,0)
        self.sample(.8,1)
        self.assertNotIn('power', self.desk.panel.target)
        self.busy.unfinished_tasks = 0
        self.sample(.8,1)
        self.sample(1,1)
        self.assertEqual(self.sent,[('set','CombinedHandle',-.9)])

    def test_shared_keyboard_controls_only_undo_the_braking_steps(self):
        self.desk.d.pop('_handles')
        self.desk.d.pop('CombinedHandle')
        self.sample(0,0)
        for _ in range(10):
            self.sample(.8,.75)
        self.assertEqual(self.sent,[('key','D')]*6)
        for _ in range(10):
            self.sample(.8,0)
        self.sample(.9,0)
        self.assertEqual(self.sent,[('key','D')]*6+[('key','A')]*6)
        self.sample(0,0)
        self.sample(.5,0)
        self.assertEqual(len(self.sent),13)
        self.assertEqual(self.sent[-1],('key','A'))


if __name__ == '__main__':
    unittest.main()
