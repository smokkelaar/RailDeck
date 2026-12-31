"""Synthetic TSC-X input with no game, keyboard or cab-axis feedback."""
from types import SimpleNamespace
import unittest

from desk import Desk
from handles import for_cab, neutral
from profiles import CATALOG


class RelativeAxes(unittest.TestCase):
    def select(self, short='SNG 3'):
        t = self.desk = Desk()
        t.demo = None
        t.p = next(p for p in CATALOG if p['short'] == short)
        actor = t.p['aliases'][0]
        t.epoch = (1, actor, 'mock', 'F')
        t.d = {'_id': t.epoch, 'class': actor, '_profile': t.p, 'speed': 0.}
        t.sim = SimpleNamespace(snapshot=t.d, status='mock')
        self.sent = []
        t.ctrl = SimpleNamespace(pending=SimpleNamespace(unfinished_tasks=0),
                                 queue=lambda i, a, epoch: self.sent.append(a))
        self.now = 0.
        return t

    def sample(self, power, brake, n=1, focus=True):
        axes = {'power': ['X', 0., 1.], 'brake': ['Y', 0., 1.]}
        state = ('mock', {'X': power, 'Y': brake}, set())
        for _ in range(n):
            self.now += .05
            self.desk.panel.sample(state, {'enabled': True, 'axes': axes}, self.now, focus)

    def test_return_from_initial_position_does_not_cross_idle(self):
        for p in CATALOG:
            if not p['combined']:continue
            for start in ((0, 1), (1, 0), (0, .5)):
                with self.subTest(train=p['short'], initial=start):
                    t = self.select(p['short'])
                    self.sample(*start)
                    self.sample(0, 0, 10)
                    self.assertFalse(self.sent)
                    # The XL still exposes deliberate single-step commands.
                    t.down(25)
                    t.up(25)
                    self.assertEqual(self.sent, [('key', 'A')])

    def test_release_can_only_reverse_dispatched_braking(self):
        self.select()
        self.sample(0, .5)
        self.sample(0, 1, 2)
        self.sample(0, 0, 10)
        self.assertEqual(self.sent, [('key', 'D')]*2 + [('key', 'A')]*2)

    def test_brake_release_does_not_restore_previous_power(self):
        self.select()
        self.sample(0, 0)
        self.sample(.5, 0, 8)
        self.sample(.5, 1, 8)
        self.sample(.5, 0, 10)
        self.assertEqual(self.sent, [('key', 'A')]*4 + [('key', 'D')]*8 + [('key', 'A')]*4)
        self.sample(0, 0, 8)
        self.assertEqual(len(self.sent), 16)
        self.sample(.5, 0, 8)
        self.assertEqual(self.sent[16:], [('key', 'A')]*4)

    def test_focus_loss_or_xl_control_discards_previous_steps(self):
        for reset in ('focus', 'xl', 'cab'):
            with self.subTest(reset=reset):
                t = self.select()
                self.sample(0, 0)
                self.sample(0, .5, 6)
                self.assertEqual(self.sent, [('key', 'D')]*4)
                if reset == 'focus':
                    self.sample(0, .5, focus=False)
                elif reset == 'xl':
                    t.down(27)
                    t.up(27)
                else:
                    t.d['_id'] = t.epoch = (2, t.d['class'], 'next', 'B')
                self.sent.clear()
                self.sample(0, .5)
                self.sample(0, 0, 8)
                self.assertFalse(self.sent)

    def test_direct_handle_disappears_during_return(self):
        t = self.select()
        actor = t.d['class']
        steps = for_cab(actor, 'F')['CombinedHandle'][1]
        t.d.update(CombinedHandle=neutral(actor), _handles={'CombinedHandle': steps})
        self.sample(0, 0)
        self.sample(0, 1)
        self.assertEqual(self.sent, [('set', 'CombinedHandle', steps[0])])
        t.d.pop('_handles')
        t.d.pop('CombinedHandle')
        self.sample(0, 0, 10)
        self.assertEqual(len(self.sent), 1)

    def test_unconfirmed_shared_power_cannot_step_through_direction_or_dynamic_brake(self):
        for short in ('Arrow III','ALP-46','ALP-45DP','NJT ML','Rotem','Palm Cloud','AC4400'):
            with self.subTest(train=short):
                self.select(short)
                self.sample(0, 0)
                self.sample(1, 0, 10)
                self.assertFalse(self.sent)
                self.sample(1, 1)
                self.assertEqual(self.sent, [('key', "'")])

    def test_separate_brake_still_uses_its_own_release_key(self):
        self.select('BR 111')
        self.sample(0, 1)
        self.sample(0, 0, 10)
        self.assertEqual(self.sent, [('key', ';')]*8)
