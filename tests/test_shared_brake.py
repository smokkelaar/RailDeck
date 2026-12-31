"""One US cab lever can serve both traction and dynamic braking."""
from unittest import TestCase
from unittest.mock import Mock, call, patch

import cab
import handles
from controller import Control
from simulator import Sim, SimError
from tests.test_german_cabs import fixture


ALP = 'RVM_MRT_NJT_ALP-46_C'
AC = 'AC4400CW_RVM_C'
T = 'Throttle'


class SharedBrakeTests(TestCase):
    def setUp(self):
        self.focus = self.enterContext(patch('controller.active_game', return_value=True))
        self.enterContext(patch('controller.tap', side_effect=AssertionError('Unexpected keyboard fallback')))

    def test_idle_uses_the_actual_cab_detent(self):
        for end in ('F','B'):
            for value, expected in ((.51, True),(.515,True),(.475,False),(.555,False)):
                sim,d = fixture(ALP,end,Throttle=value)
                self.assertEqual(cab.build('standen',sim.profile,d)[8].active, expected)
                self.assertEqual(cab.build('techniek',sim.profile,d)[20].action[0:1]==('shared_brake',)
                                 and cab.build('techniek',sim.profile,d)[20].active, expected)

    def test_every_step_then_release_with_service_brake_unchanged(self):
        self.assertEqual(set(handles.SHARED_BRAKE),set(handles.SHARED_POWER))
        for actor,steps in handles.SHARED_BRAKE.items():
            for side in (('F','B') if actor==ALP else ('',)):
                with self.subTest(actor=actor,side=side):
                    sim,d = fixture(actor,side)
                    if actor==ALP:d[T]=.51
                    normal_brake=d['TrainBrake']
                    self.assertEqual(steps[0],d['_handles'][T][0])
                    self.assertEqual(list(steps),sorted(set(steps),reverse=True))
                    ctrl=Control(sim,Mock())
                    sim.set.side_effect=d.__setitem__
                    try:
                        for slot,targets in ((11,steps[1:]),(10,steps[-2::-1]),(11,steps[1:3]),(20,steps[:1])):
                            for target in targets:
                                key=cab.build('techniek',sim.profile,d)[slot]
                                self.assertEqual(key.action[:2],('shared_brake',T))
                                ctrl.perform(slot,key.action,d['_id'])
                                self.assertEqual(sim.set.call_args,call(T,target))
                                self.assertEqual(cab.power_blocked(d), target!=steps[0])
                                if target!=steps[0]:
                                    self.assertFalse(cab.axis_action(sim.profile,d,'power',1))
                                    self.assertNotIn('power',cab.normalized(sim.profile,d))
                                self.assertEqual(normal_brake,d['TrainBrake'])
                                self.assertEqual(cab.axis_action(sim.profile,d,'brake',1)[1],'TrainBrake')
                        self.assertEqual(d[T],steps[0])
                        ctrl.notice.assert_not_called()
                    finally:
                        ctrl.close()

    def test_setup_and_first_brake_are_two_separate_steps(self):
        sim,d=fixture(AC,Throttle=-.2)
        self.assertEqual(cab.electric_brake(d),'Setup')
        self.assertEqual(cab.electric_brake(dict(d,Throttle=-.3)),'B1')
        self.assertEqual(cab.electric_brake(dict(d,Throttle=-1.)),'B8')
        self.assertEqual(cab.electric_brake(dict(d,Throttle=.2)),'Los')

    def test_api_allows_only_the_current_handle_and_never_blindly_retries(self):
        for actor,steps in handles.SHARED_BRAKE.items():
            sim,d=fixture(actor)
            sim.handles=handles.for_cab(actor,'F')
            sim.special={}
            sim.fast={T}
            sim.options=lambda name:Sim.options(sim,name)
            self.assertEqual(sim.options(T),d['_handles'][T]+steps[1:])
            Sim.set(sim,T,steps[1])
            self.assertIn(f'.InputValue?Value={steps[1]:.7f}',sim.request.call_args.args[0])
            with self.assertRaises(SimError):
                Sim.set(sim,T,-.613)
            sim.request.reset_mock()
            sim.request.side_effect=SimError('ConnectionAbortedError')
            sim.read.side_effect=lambda *args: d['_handles'][T][1]
            with self.assertRaises(SimError):
                Sim.set(sim,T,steps[1])
            self.assertEqual(sim.request.call_count,1)
            d['_nodes']={}
            self.assertEqual(sim.options(T),d['_handles'][T])

    def test_stale_brake_command_cannot_cut_power_and_vice_versa(self):
        sim,d = fixture(AC)
        ctrl=Control(sim,Mock())
        self.addCleanup(ctrl.close)
        brake=cab.build('techniek',sim.profile,d)[11].action
        power=cab.axis_action(sim.profile,d,'power',1)
        for actual in (.3,1.,None,False,-.111,float('nan')):
            sim.read.side_effect=lambda field:actual
            ctrl.perform(11,brake,d['_id'])
            sim.set.assert_not_called()
        sim.read.side_effect=lambda field:-.2
        ctrl.perform(24,power,d['_id'])
        sim.set.assert_not_called()
        sim.read.side_effect=lambda field:.2
        ctrl.perform(24,('set',T,-.2),d['_id'])
        ctrl.perform(11,('shared_brake',T,4),d['_id'])
        self.focus.return_value=False
        ctrl.perform(11,brake,d['_id'])
        sim.set.assert_not_called()

    def test_unavailable_or_changed_cab_blocks_commands(self):
        sim,d=fixture(ALP,'F')
        ctrl=Control(sim,Mock())
        self.addCleanup(ctrl.close)
        cmd=cab.build('techniek',sim.profile,d)[11].action
        for changes in (dict(_nodes={T:'PowerHandle_B'}),dict(_handles={}),dict(_id=None),
                        dict(_id=(1,ALP,'vehicle','')),dict(Throttle=.555),dict(Throttle=None)):
            current=dict(d,**changes)
            for key in cab.build('techniek',sim.profile,current)[10:12]:
                self.assertFalse(key.action)
        def swap(field):
            sim.snapshot=dict(d,_id=(77,ALP,'vehicle','B'))
            return .51
        sim.read.side_effect=swap
        ctrl.perform(11,cmd,d['_id'])
        sim.set.assert_not_called()
