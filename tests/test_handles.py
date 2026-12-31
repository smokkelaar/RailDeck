"""Offline tests for the shipped handle profiles, independent of the simulator."""
import json
from pathlib import Path
import unittest

import handles


class HandleTests(unittest.TestCase):
    def test_ice_and_talent_reverser_nodes(self):
        for train in ('ICE 3M','ICE T'):
            self.assertEqual(handles.direction_controls(train,''),
                             {'Reverser': ('Reverser',(0,.5,1))})
        for route in ('DLG','KAH','DRA'):
            for end in ('T1','T2'):
                actor=f'RVM_{route}_DB_BR442_{end}_C_123'
                node='Reverser' if route=='DLG' else 'Reverser (Irregular Level)'
                self.assertEqual(handles.direction_controls('BR 442','',actor),
                                 {'Reverser': (node,(0,.5,1))})

    def test_njt_lap_and_power(self):
        alp='RVM_MRT_NJT_ALP-46_C'
        for actor in (alp,'RVM_MRT_NJT_ALP45DP_C','RVM_TTC_NJT_BiLevels_CabCar_C'):
            for side in ('F','B'):
                data=handles.for_cab(actor,side)
                self.assertEqual(data['TrainBrake'][1],(0,.2,.4,.6))
                self.assertNotIn(.8,data['TrainBrake'][1])
                self.assertTrue(handles.in_power_range(handles.guarded_power(actor),data['Throttle'][1][0]))
        self.assertEqual(handles.for_cab(alp,'B')['Throttle'][0],'PowerHandle_B')
        self.assertFalse(handles.in_power_range(handles.guarded_power(alp),.475))
        self.assertTrue(handles.in_power_range(handles.guarded_power(alp),.51))

    def test_inventory(self):
        inventory = json.loads((Path(__file__).resolve().parents[1] / "src" / "inventory.json").read_text("utf-8"))
        actors = {a for profile in inventory for a in profile["aliases"] if a.endswith("_C")}
        self.assertFalse(handles._profiles.keys() - actors)
        for actor in actors:
            for cab in ("", "F", "B"):
                with self.subTest(actor=actor, cab=cab):
                    roles = handles.for_cab(actor, cab)
                    self.assertLessEqual(roles.keys(), {"Throttle", "TrainBrake", "CombinedHandle","LocoBrake"})
                    for name, steps in roles.values():
                        self.assertNotIn("{", name)
                        self.assertIsInstance(steps, tuple)
                        self.assertGreater(len(steps), 1)
                        self.assertEqual(steps, tuple(sorted(set(steps))))
                        self.assertTrue(all(-1 <= v <= 1 for v in steps))
                    if "CombinedHandle" in roles:
                        self.assertEqual(len(roles), 1)
                        steps = roles["CombinedHandle"][1]
                        self.assertIn(handles.neutral(actor), steps[1:-1])

    def test_brake_limits(self):
        for actor, full, coast in (
            ("RVM_ZGN_NS_SNG3_Cab_mBk_C", -.9, 0.),
            ("RVM_TTC_Class323_DMS_A_C", -.6, 0.),
            ("RVM_RIV_XC_Class220_DMF_C", -.75, 0.),
            ("RVM_RIV_GWR_Class802_09_L_DPTF_C", -.9, 0.),
            ("RVM_DLG_DB_BR442_T1_C", -.95, 0.),
            ("RVM_MKN_DB_BR425_RearCab_C", .1, .5),
            ("RVM_SBN_OBB_4024_T1_C", .1, .5),
        ):
            steps = handles.for_cab(actor, "")["CombinedHandle"][1]
            self.assertEqual((steps[0], handles.neutral(actor), steps[-1]), (full, coast, 1.))
        brake = handles.for_cab("RVM_ZGN_NS_ICMm3_mBfk_C", "")["TrainBrake"][1]
        self.assertEqual((brake[0], brake[-1]), (.3, .8))

    def test_cab_and_fallback(self):
        actor = "RVM_DLG_DB_BR146-2_C"
        self.assertEqual(handles.for_cab(actor, ""), {})
        self.assertEqual(handles.for_cab(actor, "B")["Throttle"][0], "Throttle_B")
        self.assertEqual(handles.for_cab(actor, "F")["TrainBrake"][0], "TrainBrake_F")
        self.assertEqual(handles.for_cab(actor + "_1", "F"), handles.for_cab(actor, "F"))
        self.assertEqual(handles.for_cab("RVM_MRT_NJT_ALP-46_C", "B")['LocoBrake'][0], 'IndependentBrake_B')
        self.assertEqual(set(handles.for_cab("AC4400CW_RVM_C", "")), {"TrainBrake","Throttle","LocoBrake"})


if __name__ == "__main__":
    unittest.main()
