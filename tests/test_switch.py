"""Offline end-to-end checks for simulator polling, cab changes and commands."""
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from urllib.parse import parse_qs, unquote

# The app uses sibling imports. Support running tests from the project root too.
with patch.object(sys, "path", [str(Path(__file__).resolve().parent), *sys.path]):
    import simulator as sim
    import handles, lamps
    from profiles import CATALOG
    from cab import PAGES, build


ICM = "RVM_ZGN_NS_ICMm3_mBfk_C"
BR146 = "RVM_DLG_DB_BR146-2_C"
TALENT = "RVM_DRA_DB_BR442_T1_C"
ROOT = "CurrentDrivableActor"


class FakeTSW:
    """Keep subscriptions across seat changes, as the current-actor API does."""
    def __init__(self):
        self.subscriptions = {}
        self.calls = []
        self.patches = []
        self.readonly = set()
        self.offline = False
        self.driver_only = False
        self.tfw_side = ''
        self.load(None, None)

    def load(self, actor, vehicle, cab=""):
        self.actor, self.vehicle, self.cab = actor, vehicle, cab
        self.speed = 12.5
        self.door_lock = None
        self.positions = {}
        if actor == ICM:
            self.positions.update(TrainBrake=.3, Throttle=0., TrainLights=0., Reverser=.5)
        elif actor == BR146:
            for side in ("F", "B"):
                for node in ("Throttle", "TrainBrake", "Reverser", "CabLights",
                             "PassengerLights", "SignalLights", "WiperSwitch", "InstrumentLights"):
                    self.positions[node + "_" + side] = 0.
        elif actor == TALENT:
            self.positions = {"ThrottleAndBrake (Irregular Lever)": 0.,
                              "CabinLights (Irregular Lever)": .5}

    def values(self, path):
        if self.actor is None:
            return None
        if path == ROOT + ".ObjectClass":
            return {"ObjectClass": self.actor}
        if path == ROOT + ".VehicleID":
            return {"VehicleID": self.vehicle}
        if path == ROOT + ".Function.HUD_GetSpeed":
            return {"Speed (ms)": self.speed}
        if path in [ROOT + ".Property." + n for n in ("CurrentBrakeMode", "AutomaticBrake_F_Mode", "AutomaticBrake_B_Mode")]:
            return {"Value":1}
        if path.startswith(ROOT+'/') and path.endswith('.Function.GetCurrentOutputValue'):
            node=path[len(ROOT)+1:].split('.')[0]
            if node in ('Bell','UndercarBell','Bell_F','Bell_B'):
                return {"ReturnValue":0}
        if path == ROOT + ".Function.GetDoorInterlockState" and self.door_lock is not None:
            return {"HasInterlock?" if 'Class153' in self.actor else "HasInterlock": self.door_lock}
        if path == ROOT + ".Function.IS_GetActiveCab":
            return {"bFront": False, "bBack": False}
        if path == ROOT + ".Function.GetActiveCab":
            if self.driver_only:
                return None
            return {"bFront": self.cab == "F", "bBack": self.cab == "B"}
        if path.startswith("DriverInput/") and path.endswith(".InputValue"):
            node = path[len("DriverInput/"):-len(".InputValue")]
            if self.tfw_side and node.startswith(self.tfw_side+'_') and node in self.positions:
                return {"InputValue": self.positions[node]}
            if node.endswith("_" + self.cab) and node in self.positions:
                return {"InputValue": self.positions[node]}
            return None
        if path.startswith(ROOT + "/") and path.endswith(".InputValue"):
            node = path[len(ROOT)+1:-len(".InputValue")]
            if node in self.positions:
                return {"InputValue": self.positions[node]}
        return None

    def __call__(self, route, verb="GET", timeout=1.2):
        self.calls.append((verb, route))
        if self.offline:
            raise sim.SimError("ConnectionRefusedError")
        if any(c in route for c in " ()"):
            raise AssertionError("Node not URL encoded")
        path, _, query = route.partition("?")
        path = unquote(path)
        args = parse_qs(query)
        if verb == "GET" and path == "info":
            return {"Meta": {"GameName": "Train Sim World 7"}}
        if verb == "GET" and path.startswith("get/"):
            values = self.values(path[4:])
            if values is None:
                raise sim.SimError("not found")
            return {"Result": "Success", "Values": values}
        if verb == "GET" and path == "list/DriverInput":
            if self.tfw_side:
                return {"Nodes":[{"Name":node} for node in self.positions if node.startswith(self.tfw_side+'_')]}
            return {"Nodes": [{"Name": node} for node in self.positions if node.endswith("_" + self.cab)]}
        if verb == "GET" and path == "list/" + ROOT:
            return {"Nodes": [{"Name": node} for node in self.positions]}
        if verb == "GET" and path.startswith("list/" + ROOT + "/"):
            node = path.split("/", 2)[2]
            if node not in self.positions:
                raise sim.SimError("not found")
            return {"NodeName": node, "Endpoints": [
                {"Name": "InputValue", "Writable": node not in self.readonly}]}
        if verb == "POST" and path.startswith("subscription/"):
            channel = args["Subscription"][0]
            entry = path[len("subscription/"):]
            self.subscriptions.setdefault(channel, set()).add(entry)
            return {"CurrentlyValid": self.values(entry) is not None}
        if path == "subscription":
            channel = args["Subscription"][0]
            if verb == "DELETE":
                self.subscriptions.pop(channel, None)
                return {"Result": "Success"}
            if verb == "GET":
                if channel not in self.subscriptions:
                    raise sim.SimError("dtg.comm.NoSuchSubscription")
                entries = []
                for entry in self.subscriptions[channel]:
                    values = self.values(entry)
                    entries.append({"Path": entry, "NodeValid": values is not None, "Values": values})
                return {"Entries": entries}
        if verb == "PATCH" and path.startswith("set/" + ROOT + "/") and path.endswith(".InputValue"):
            node = path.split("/", 2)[2].removesuffix(".InputValue")
            if node not in self.positions or node in self.readonly:
                raise AssertionError("Unexpected write: " + node)
            value = float(args["Value"][0])
            self.positions[node] = value
            self.patches.append((node, value))
            return {"Result": "Success"}
        raise AssertionError((verb, route))


class SwitchTests(unittest.TestCase):
    def setUp(self):
        self.api = FakeTSW()
        with patch.object(sim, "key_path", return_value=Mock(read_text=lambda **kw: "")):
            self.client = sim.Sim()
        self.client._request = self.api
        self.addCleanup(self.client.close)

    def ready(self):
        for _ in range(24):
            self.client._poll()
            if (self.client.valid() and not self.client.pending_checks
                    and not set(self.client.slow).difference(self.client.registered)):
                self.client._poll()  # publish the most recently confirmed control
                return self.client.snapshot
        self.fail("Cab did not become ready")

    def assert_reset(self):
        self.client._poll()
        self.assertFalse(self.client.valid())
        self.assertFalse(self.client.confirmed)
        self.assertFalse(self.client.snapshot)
        self.assertFalse(self.client.registered)
        self.assertFalse(self.api.subscriptions)

    def test_entire_catalog_both_cab_ends(self):
        for profile in CATALOG:
            for actor in profile['aliases']:
                for side in ('F','B'):
                    with self.subTest(actor=actor,cab=side):
                        if self.client.subscribed:
                            self.api.load(None,None)
                            self.assert_reset()
                        self.api.load(actor,'test',side)
                        controls={**handles.for_cab(actor,side), **lamps.for_cab(actor,side)}
                        self.api.positions.update({node:steps[0] for node,steps in controls.values()})
                        data=self.ready()
                        self.assertEqual(data['_profile']['name'],profile['name'])
                        if not profile['icm']:
                            for role,(node,steps) in controls.items():
                                self.assertIn(role,data)
                                self.assertIn(role,self.client.confirmed)
                                self.client.set(role,steps[-1])
                                self.assertEqual(self.api.patches[-1][0],node)
                        for page in set(PAGES)-{'fleet'}:
                            self.assertEqual(len(build(page,profile,data)),32)

    def test_train_cab_and_exit(self):
        self.api.load(ICM, "one")
        first = self.ready()
        self.assertTrue(first["_profile"]["icm"])
        self.assertEqual(first["speed"], 12.5)
        self.client.set("TrainLights", 1)
        self.assertEqual(self.api.patches[-1], ("TrainLights", 1.))
        self.api.load(BR146, "two", "F")
        self.assert_reset()
        front = self.ready()
        self.assertFalse(front["_profile"]["icm"])
        self.assertNotEqual(first["_id"], front["_id"])
        self.assertEqual(front["_nodes"]["Wipers"], "WiperSwitch_F")
        self.assertIn("Throttle", front["_handles"])
        self.assertIn("Cabine", front["_lamps"])
        self.client.set("Throttle", .1)
        self.client.set("Cabine", .5)
        self.assertEqual(self.api.patches[-2:], [("Throttle_F", .1), ("CabLights_F", .5)])
        self.assertEqual(self.client.read("Cabine"), .5)
        self.api.cab = "B"
        self.assert_reset()
        back = self.ready()
        self.assertNotEqual(front["_id"], back["_id"])
        self.assertEqual(back["_nodes"]["Wipers"], "WiperSwitch_B")
        self.assertEqual(back["Throttle"], 0.)
        self.client.set("TrainBrake", .2)
        self.client.set("Cabine", 1.)
        self.assertEqual(self.api.patches[-2:], [("TrainBrake_B", .2), ("CabLights_B", 1.)])
        self.api.load(None, None)
        self.assert_reset()
        self.client._poll()
        self.assertFalse(self.client.valid())
        with self.assertRaises(sim.SimError):
            self.client.set("Cabine", 0.)

    def test_driver_input_resolves_double_ended_loco(self):
        # Both explicit cab reports are unusable. Only the current desk's
        # controls exist under DriverInput, with a genuine zero throttle.
        self.api.driver_only = True
        self.api.load(BR146, "both-ends", "B")
        back = self.ready()
        self.assertIn(("GET", "list/DriverInput"), self.api.calls)
        self.assertEqual(back["_nodes"]["Throttle"], "Throttle_B")
        self.assertEqual(back["_nodes"]["Wipers"], "WiperSwitch_B")
        self.assertEqual(back["Throttle"], 0.)
        self.client.set("Cabine", .5)
        self.assertEqual(self.api.patches, [("CabLights_B", .5)])

    def test_signed_combined_and_quoted_node(self):
        self.api.load(TALENT, "three")
        data = self.ready()
        self.assertIn("CombinedHandle", data["_handles"])
        self.client.set("CombinedHandle", -.95)
        self.client.set("Cabine", .5)
        self.client._poll()
        self.assertEqual(self.client.snapshot["CombinedHandle"], -.95)
        self.assertEqual(self.api.patches, [("ThrottleAndBrake (Irregular Lever)", -.95),
                                           ("CabinLights (Irregular Lever)", .5)])
        with self.assertRaises(sim.SimError):
            self.client.set("CombinedHandle", -1.)

    def test_tfw_large_and_small_cabs_ignore_ambiguous_front_back(self):
        self.api.load('RVM_TFW_Class153_PRM_C','153A','F')
        for side in ('L','S'):
            for name in ('Throttle_IrregularLever','TrainBrake_IrregularLever','AWSAcknowledge_PushButton'):
                self.api.positions[side+'_'+name]=0.
        self.assertFalse(self.ready()['_handles'])
        self.api.tfw_side='S'
        self.client.next_cab_check=0
        self.assert_reset()
        self.assertEqual(self.ready()['_nodes']['Throttle'],'S_Throttle_IrregularLever')
        self.client.set('Throttle',.1429)
        self.api.tfw_side='L'
        self.assert_reset()
        self.assertEqual(self.ready()['_nodes']['TrainBrake'],'L_TrainBrake_IrregularLever')
        self.client.set('TrainBrake',.5)
        self.assertEqual(self.api.patches,[('S_Throttle_IrregularLever',.1429),('L_TrainBrake_IrregularLever',.5)])

    def test_only_exact_pressure_names_on_the_simulation_node(self):
        unknown=sim.pressure_fields('generic')
        listing=dict(NodePath=ROOT+'/Simulation',NodeName='Simulation',
                     Nodes=[{'Name':k} for k in ('BrakeCylinderControl','AirPipe (BP) F','BrakePipeDemand',
                                                'BrakeCylinder_Auto','EqualisingReservoir','MainReservoirControl')])
        self.assertEqual(sim.pressure_fields('generic',listing),unknown)
        hsp={**listing,'Nodes':[{'Name':n} for n in ('AirPipe (BP)','MR (AirPipe)','BrakeCylinder_1')]}
        hsp_fields=sim.pressure_fields('RVM_BOW_MBTA_HSP46_C',hsp)
        self.assertIn('/MR%20%28AirPipe%29.',sim.api_path(hsp_fields['MR'][0]))
        self.assertIn('/BrakeCylinder_1.',hsp_fields['BrakeCylinder1'][0])
        unit={**listing,'Nodes':[{'Name':n} for n in ('MR (AirPipe)','BrakeCylinder_Direct_P',
                                                      'ParkingBrakeCylinder','BrakeCylinder_1_1')]}
        for end in ('A','B'):
            railcar=sim.pressure_fields('RVM_TTC_Class323_DMS_'+end+'_C',unit)
            self.assertIn('/BrakeCylinder_1_1.',railcar['BrakeCylinder1'][0])
            self.assertEqual(railcar['BP'],unknown['BP'])
            self.assertIn('/MR%20%28AirPipe%29.',sim.api_path(railcar['MR'][0]))
        locomotive={**listing,'Nodes':[{'Name':n} for n in ('MainRes','AirPipe (MR)','AirPipe (BP)',
                                                            'BrakeCylinder','BrakeCylinder_1')]}
        freight=sim.pressure_fields('RVM_SEH_EWS_Class66_C',locomotive)
        self.assertIn('/MainRes.',freight['MR'][0])
        self.assertIn('/BrakeCylinder.',freight['BrakeCylinder1'][0])
        self.assertIn('/AirPipe (BP).',freight['BP'][0])
        alp={**listing,'Nodes':[{'Name':n} for n in ('BP_F (AirHose)','Reservoir (EQ)',
                                                      'BP (AirPipe)','MR (AirPipe)','BrakeCylinder')]}
        alp_fields=sim.pressure_fields('RVM_MRT_NJT_ALP-46_C',alp)
        self.assertIn('/BP%20%28AirPipe%29.',sim.api_path(alp_fields['BP'][0]))
        self.assertIn('/MR%20%28AirPipe%29.',sim.api_path(alp_fields['MR'][0]))
        listing['Nodes'].extend({'Name':k} for k in ('MainReservoir','BrakeCylinder','AirPipe (BP)'))
        fields=sim.pressure_fields('generic',listing)
        self.assertIn('/MainReservoir.',fields['MR'][0])
        self.assertIn('/BrakeCylinder.',fields['BrakeCylinder1'][0])
        self.assertIn('/AirPipe (BP).',fields['BP'][0])
        self.assertEqual(sim.pressure_fields('generic',{**listing,'NodeName':'Other'}),unknown)
        listing['Nodes'].extend({'Name':k} for k in unknown)
        self.assertEqual(sim.pressure_fields('generic',listing),unknown)

    def test_air_pressures_follow_the_current_cab(self):
        actor='RVM_DLG_DB_766pbzfa_C'
        self.api.load(actor,'cabcar','F')
        self.ready()
        fields=self.client.fields
        self.assertEqual(sim.api_path(fields['BP'][0]),ROOT+'/Simulation/AirPipe%20%28BP%29.Pressure_BAR_G')
        self.assertEqual(fields['MR'][0],ROOT+'/Simulation/MainRes.Pressure_BAR_G')
        self.assertEqual(fields['BrakeCylinder1'][0],ROOT+'/Simulation/BrakeCylinder.Pressure_BAR_G')
        readings={'BP':3.3,'MR':9.02,'BrakeCylinder1':4.41}
        entries=[dict(NodeValid=True,Path=sim.api_path(fields[k][0]),Values={'Pressure_BAR_G':v})
                 for k,v in readings.items()]
        self.assertEqual(sim.decode(entries,self.client.paths),readings)
        self.api.load(None,None)
        self.assert_reset()
        self.api.load('RVM_SBN_OBB_4024_T1_C','talent','F')
        self.ready()
        self.assertEqual(self.client.fields['BrakeCylinder1'][0],ROOT+'/Simulation/BrakeCylinder_11.Pressure_BAR_G')
        self.assertEqual(self.client.fields['BP'],sim.FIELDS['BP'])
        self.assertEqual(sim.decode(entries,self.client.paths),{})

    def test_startup_checks_precede_optional_lamps(self):
        for actor in ('RVM_DLG_DB_766pbzfa_C','RVM_MKN_DB_BR111_C','RVM_SBN_OBB_4024_T1_C'):
            self.api.load(actor,'cab','F')
            self.client.prepare(actor,'cab')
            pending=self.client.pending_checks
            self.assertIn('MasterKey',pending)
            self.assertIn('Reverser',pending)
            for keys in (pending,self.client.slow):
                order=[k in sim.STARTUP_FIELDS for k in keys]
                self.assertEqual(order,sorted(order,reverse=True))

    def test_readonly_and_unavailable(self):
        self.api.load(BR146, "four", "F")
        self.api.readonly.update(("Throttle_F", "CabLights_F", "WiperSwitch_F"))
        data = self.ready()
        self.assertNotIn("Throttle", data["_handles"])
        self.assertNotIn("Cabine", data["_lamps"])
        self.assertNotIn("Wipers", data["_special"])
        for key in ("Throttle", "Cabine", "Bureau", "Wipers"):
            with self.assertRaises(sim.SimError):
                self.client.set(key, 1.)
        self.assertEqual(self.api.patches, [])

    def test_minimum_brake_does_not_confirm_a_different_step(self):
        levels=(.1,.14,.18,.22,.26,.30,.34,.38,.405,.5,.59)
        self.assertFalse(sim.same_detent(.401,.38,levels))
        self.assertTrue(sim.same_detent(.401,.405,levels))
        self.assertTrue(sim.same_detent(.41,.405,levels))
        self.assertFalse(sim.same_detent(.38,.405,levels))
        self.assertTrue(sim.same_detent(.101,.1,levels))
        self.assertFalse(sim.same_detent(None,.1,levels))
        self.assertFalse(sim.same_detent(float('nan'),.1,levels))

    def test_patch_reply_lost_before_and_after_write(self):
        self.api.load(BR146, "four", "F")
        self.ready()
        attempts=[]
        def disconnected(route, verb, timeout):
            if verb == 'PATCH':
                attempts.append(route)
                if len(attempts)==2:self.api(route,verb,timeout)
                raise sim.SimError('ConnectionAbortedError')
            return self.api(route,verb,timeout)
        self.client._request=disconnected
        self.client.set("Cabine", .5)
        self.assertEqual(len(attempts),2)
        self.assertEqual(self.api.patches,[("CabLights_F",.5)])

    def test_no_retry_after_cab_change(self):
        self.api.load(BR146,"four","F")
        self.ready()
        def change(route,verb,timeout):
            if verb=='PATCH':
                self.api.load(BR146,"five","F")
                raise sim.SimError('ConnectionAbortedError')
            return self.api(route,verb,timeout)
        self.client._request=change
        with self.assertRaises(sim.SimError):
            self.client.set("Cabine",.5)
        self.assertEqual(self.api.patches,[])

    @patch('simulator.time.sleep')
    def test_111_lost_reply_checks_demand_before_retry(self, delay):
        actor='RVM_MKN_DB_BR111_C'
        self.api.load(actor,'111','F')
        self.api.positions.update(TrainBrake_F=.1,Throttle_F=0.)
        self.ready()
        self.assertIn('ValveDemand',self.client.fields)
        for lever,demand,count,ok in ((.1,0.,1,True), (.1,.6,2,True),
                                       (.8,.6,1,False), (.1,1.,1,False)):
            attempts=[]
            def lost(route,verb,timeout):
                if verb=='PATCH':
                    attempts.append(route)
                    if len(attempts)==1:raise sim.SimError('ConnectionAbortedError')
                    return {}
                return self.api(route,verb,timeout)
            self.client._request=lost
            with patch.object(self.client,'read', side_effect={
                    'TrainBrake':lever,'ValveDemand':demand,'class':actor,'vehicle':'111'}.get):
                if ok:
                    self.client.set('TrainBrake',.105)
                else:
                    with self.assertRaises(sim.SimError):self.client.set('TrainBrake',.105)
                self.assertEqual(len(attempts),count)

    def test_same_class_different_vehicle_then_unknown(self):
        self.api.load(BR146, "first", "F")
        previous = self.ready()["_id"]
        self.api.load(BR146, "next", "F")
        self.assert_reset()
        self.assertNotEqual(self.ready()["_id"], previous)
        self.api.load("RVM_UNLISTED_C", "last", "F")
        self.assert_reset()
        data = self.ready()
        self.assertEqual(data["_handles"], {})
        self.assertEqual(data["_lamps"], {})
        with self.assertRaises(sim.SimError):
            self.client.set("Throttle", .1)
        self.assertEqual(self.api.patches, [])

    def test_recover_subscription_and_stale_sample(self):
        self.api.load(BR146, "five", "F")
        old = self.ready()["_id"]
        self.client.last -= 5
        self.assertFalse(self.client.valid())
        self.api.subscriptions.clear()
        with self.assertRaises(sim.SimError) as err:
            self.client._poll()
        self.client.recover(err.exception)
        self.assertFalse(self.client.valid())
        self.assertIsNone(self.client.identity)
        with self.assertRaises(sim.SimError):
            self.client.set("Throttle", .1)
        self.assertNotEqual(self.ready()["_id"], old)
        self.api.offline = True
        for _ in range(2):
            with self.assertRaises(sim.SimError) as err:
                self.client._poll()
            self.client.recover(err.exception)
        self.assertFalse(self.client.online)
        self.assertFalse(self.client.valid())
        self.assertFalse(self.client.confirmed)
        self.assertIsNone(self.client.identity)
        self.api.offline = False
        self.api.load(ICM, "six")
        self.assertTrue(self.ready()["_profile"]["icm"])
        self.assertEqual(self.api.patches, [])


if __name__ == "__main__":
    unittest.main()
