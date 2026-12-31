"""Additional physical TSC-X selector assignments with a simulated device."""
from unittest import TestCase
from unittest.mock import Mock, patch

import calibration
import simulator
from cab import build, TSC_MAP, TSC_SELECTORS
from desk import Desk
from layout import speed_kmh
from profiles import CATALOG
from tests.test_live_pages import confirmed


class Selectors(TestCase):
    def test_worker_rechecks_speed_after_queued_selector_press(self):
        from controller import Control
        from tests.test_german_cabs import fixture
        for shown,actual in ((.08,0.),(0.,-.04),(0.,.08),(0.,None),(0.,False),(0.,float('nan'))):
            with self.subTest(dashboard=shown,live=actual),patch('controller.active_game',return_value=True):
                actor='RVM_DLG_DB_BR146-2_C'
                sim,d=fixture(actor,'F',speed=shown)
                ctrl=Control(sim,Mock())
                try:
                    sim.read.side_effect=lambda key: actual if key=='speed' else d[key]
                    action=build('rijden',sim.profile,d)[16].action
                    self.assertEqual(action[:2],('set','Reverser'))
                    ctrl.perform(64+list(TSC_MAP).index('forward'),action,d['_id'])
                    sim.set.assert_not_called()
                    ctrl.notice.assert_called_once()
                finally:
                    ctrl.close()

    def test_bad_speed_does_not_light_the_speed_key_or_count_as_standstill(self):
        for value in (None,True,False,float('nan'),float('inf'),-150,'0'):
            data={'speed':value}
            self.assertIsNone(speed_kmh(data))
            for name in ('speed','atbspeed'):
                path,key=simulator.FIELDS[name]
                system,flag=simulator.FIELDS['atbrun']
                reply=[dict(Path=system,NodeValid=True,Values={flag:True}),
                       dict(Path=path,NodeValid=True,Values={key:value})]
                self.assertNotIn('speed',simulator.decode(reply))
        self.assertEqual(speed_kmh({'speed':0}),0)
        self.assertEqual(speed_kmh({'speed':-10}),36)

    def setUp(self):
        self.desk = Desk()
        self.addCleanup(self.desk.close)
        self.desk.execute = Mock()
        self.config = {'enabled': True, 'buttons': {
            '1':'forward', '2':'centre', '3':'reverse', '4':'master', '5':'emergency'}}

    def sample(self,*buttons,focused=True):
        self.desk.panel.sample(('TSC-X',{},set(buttons)),self.config,1.,focused)

    def test_existing_assignments_and_axis_ids_are_preserved(self):
        self.assertEqual(list(TSC_MAP),list(calibration.ACTIONS))
        self.assertEqual(list(TSC_MAP)[:11],['ack','release','override','horn','sand','doors_l',
                                              'doors_r','lights','wiper','safety','emergency'])
        self.assertLessEqual(len(TSC_MAP)+64,80)

    def test_direct_controls_at_standstill_match_deck_for_every_train(self):
        totals=dict.fromkeys(TSC_SELECTORS,0)
        desk=self.desk
        for p in CATALOG:
            for actor in p['aliases']:
                with self.subTest(actor=actor),patch.object(simulator,'key_path',return_value=Mock()):
                    client=simulator.Sim()
                    try:
                        data,_=confirmed(client,p,actor,'F')
                    finally:
                        client.close()
                    desk.demo,desk.p,desk.d=None,p,{**data,'speed':0.}
                    desk.panel.detach()
                    self.sample()
                    for i,(role,(page,slot)) in enumerate(TSC_SELECTORS.items(),1):
                        expected=build(page,p,desk.d)[slot].action
                        self.desk.execute.reset_mock()
                        self.sample(i)
                        self.sample(i)
                        self.sample()
                        if expected[:2] in (('set','Reverser'),('set','TubeDirection'),
                                            ('arrow','ArrowHandle'),('step','MasterKey'),
                                            ('step','TubeKey'),('step','ArrowPlug')):
                            totals[role]+=1
                            desk.execute.assert_called_once_with(64+list(TSC_MAP).index(role),expected)
                        else:
                            desk.execute.assert_not_called()
                        self.assertFalse(desk.held or desk.pressed)
        self.assertTrue(all(n>0 for n in totals.values()))

    def test_no_selector_when_reconnecting_moving_or_pressing_two(self):
        self.sample(1)
        self.sample(1)
        self.sample()
        self.sample(1,3)
        self.sample(1)
        self.sample()
        self.sample(1,4)
        self.sample(4)
        self.sample()
        self.sample(2,focused=False)
        self.sample(2)
        self.sample()
        for speed in (.05,-.05,True,float('nan'),None):
            self.desk.d['speed']=speed
            for i in range(1,5):
                self.sample(i)
                self.sample()
        self.desk.execute.assert_not_called()
        self.desk.d['speed']=0.
        self.sample(1,5)
        self.sample()
        self.desk.execute.assert_called_once()
        self.assertEqual(self.desk.execute.call_args.args[1][0],'emergency')
