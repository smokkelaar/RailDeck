"""Offline tests for the shipped handle profiles, independent of the simulator."""
import json
from pathlib import Path
import unittest

if __package__:
    from . import handles
else:
    import handles


class HandleTests(unittest.TestCase):
    def test_inventory(self):
        inventory = json.loads(Path(__file__).with_name("inventory.json").read_text("utf-8"))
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
