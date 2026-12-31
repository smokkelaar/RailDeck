"""Only an explicit stationary reset can close a dedicated emergency valve."""
import unittest
from unittest.mock import Mock, patch

import cab
from controller import Control
import handles
from profiles import CATALOG
from protection import for_cab


class EmergencyValve(unittest.TestCase):
    @patch('controller.tap',side_effect=AssertionError('unexpected key press'))
    @patch('controller.active_game',return_value=True)
    @patch('controller.time.sleep')
    def test_apply_twice_and_reset_only_at_rest(self, delay, focus, tap):
        for p in CATALOG:
            if p['short'] not in ('BR 143','BR 111','DB 766','766 TTC'):continue
            for actor in p['aliases']:
                for side in ('F','B'):
                    with self.subTest(actor=actor,side=side):
                        roles=handles.for_cab(actor,side)
                        special={**for_cab(actor,side),**handles.direction_controls(p['short'],side,actor)}
                        ident=(12,actor,'unit',side)
                        d={'class':actor,'_id':ident,'_profile':p,'EmergencyValve':0,'speed':1.5,
                           '_special':{k:v[1] for k,v in special.items()},
                           '_nodes':{k:v[0] for k,v in {**roles,**special}.items()},
                           '_handles':{k:v[1] for k,v in roles.items()}}
                        power='TapChanger' if p['short']=='BR 111' else 'Throttle'
                        d.update(TrainBrake=roles['TrainBrake'][1][-1])
                        d[power]=0.
                        sim=Mock(profile=p,snapshot=d,slow_sample=float('inf'))
                        sim.read.side_effect=d.__getitem__
                        sim.set.side_effect=d.__setitem__
                        sim.valid.return_value=True
                        ctrl=Control(sim,Mock())
                        self.addCleanup(ctrl.close)
                        def apply():
                            cmd=cab.build('rijden',p,d)[31].action
                            self.assertEqual(cmd,('emergency','EmergencyValve'))
                            ctrl.perform(31,cmd,ident)
                        def reset():
                            cmd=cab.build('safety',p,d)[16].action
                            self.assertEqual(cmd,('set','EmergencyValve',0))
                            ctrl.perform(16,cmd,ident)
                        self.assertFalse(cab.build('safety',p,d)[16].action)
                        apply()
                        apply()
                        reset()
                        self.assertEqual(d['EmergencyValve'],1)
                        d['speed']=0.
                        for name in (power,'TrainBrake'):
                            old=d[name]
                            d[name]=.4
                            reset()
                            self.assertEqual(d['EmergencyValve'],1)
                            d[name]=old
                        reset()
                        self.assertEqual(d['EmergencyValve'],0)
                        self.assertEqual([x.args for x in sim.set.call_args_list],
                                         [('EmergencyValve',1),('EmergencyValve',1),('EmergencyValve',0)])
                        self.doCleanups()
