"""Offline tests. No real network, device, simulator or API keys."""
import unittest
from urllib.parse import quote

if __package__:
    from .discover import (ACTOR, CAB_PATHS, cab_from_values, canonical_nodes,
                           discover, driver_cab, get_active_cab, writable)
else:
    from discover import (ACTOR, CAB_PATHS, cab_from_values, canonical_nodes,
                          discover, driver_cab, get_active_cab, writable)


class Cab:
    def __init__(self, names=(), drivers=()):
        self.calls = []
        self.routes = {"list/" + ACTOR: {"Nodes": [{"Name": n} for n in names]},
                       "list/DriverInput": {"Nodes": [{"Name": n} for n in drivers]}}

    def __call__(self, route, verb="GET", timeout=1.2):
        self.calls.append((route, verb, timeout))
        if route not in self.routes:
            raise OSError("Endpoint unavailable")
        return self.routes[route]


class Discovery(unittest.TestCase):
    def test_sng_canonical_names_and_reuse(self):
        request = Cab(["HeadLightIntensity", "WiperSpeed"])
        request.routes["list/" + ACTOR]["Nodes"].append({"NodeName": "TrainLighting"})
        children = canonical_nodes(request)
        self.assertEqual(children["HeadlightIntensity".casefold()], "HeadLightIntensity")
        for supplied in (children, children.values()):
            self.assertEqual(discover(request, children=supplied),
                             {"Wipers": "WiperSpeed", "TrainLights": "TrainLighting"})
        self.assertEqual(discover(request, children={}), {})
        self.assertEqual([route for route, _, _ in request.calls], ["list/" + ACTOR])

    def test_canonical_names_must_be_unique(self):
        request = Cab(["THROTTLE", "Throttle", "throttle", "WiperSpeed", "WiperSpeed",
                       "CabLight", "CabLight/Other", "MasterKey?Value=1"])
        self.assertEqual(canonical_nodes(request), {"cablight": "CabLight"})
        self.assertEqual(discover(request), {"CabLight": "CabLight"})
        request.routes["list/" + ACTOR]["NodeName"] = "DriverInput"
        self.assertEqual(canonical_nodes(request), {})

    def test_canonical_names_on_cancellation_and_error(self):
        request = Cab(["Throttle"])
        self.assertEqual(canonical_nodes(request, lambda: True), {})
        self.assertFalse(request.calls)
        self.assertEqual(canonical_nodes(request, lambda: bool(request.calls)), {})
        self.assertEqual(len(request.calls), 1)
        request.routes.clear()
        self.assertEqual(canonical_nodes(request), {})

    def test_node_name_variants(self):
        request = Cab()
        request.routes["list/" + ACTOR] = {
            "Result": "Success", "NodeName": ACTOR, "NodePath": ACTOR,
            "Nodes": [
                {"NodePath": ACTOR+"/TrainLights", "NodeName": "TrainLights"},
                {"NodePath": ACTOR+"/PassengerLights", "NodeName": "PassengerLights"},
                {"Name": "CabLights_F", "NodeName": "CabLights_F"},
                {"Name": "Throttle", "NodeName": "Wipers"},
                {"NodeName": "Reverser", "Endpoints": [{"EndpointName": "InputValue", "Writable": False}]},
                {"Name": "HornHigh"},
            ]}
        request.routes["list/DriverInput"] = {
            "Nodes": [{"NodePath": "DriverInput/TrainLights", "NodeName": "TrainLights"}]}
        self.assertEqual(discover(request, cab="F"),
                         {"TrainLights":"TrainLights", "CabLight":"CabLights_F", "HighHorn":"HornHigh"})
        self.assertEqual(len(request.calls), 2)

    def test_endpoint_name_variants(self):
        request = Cab()
        target = "list/" + ACTOR + "/Reverser"
        alternate = {"EndpointName":"InputValue", "Writable":True}
        data = {"NodeName":"Reverser", "Endpoints":[alternate]}
        request.routes[target] = data
        self.assertTrue(writable(request, "Reverser"))
        data["Endpoints"].append({"Name":"InputValue", "Writable":True})
        self.assertFalse(writable(request, "Reverser"))
        data["Endpoints"] = [dict(alternate, Name="Interacting")]
        self.assertFalse(writable(request, "Reverser"))
        data["Endpoints"] = [dict(alternate, Writable="true")]
        self.assertFalse(writable(request, "Reverser"))
        data["Endpoints"] = [alternate]
        data["NodeName"] = "Reverser_B"
        self.assertFalse(writable(request, "Reverser"))

    def test_exact_dutch(self):
        request = Cab(["HeadLightCenter", "Horn", "HornLow", "HornHigh", "TrainLights",
                       "HeadlightsProxy", "TracieVerlaging", "CabLightDoor", "ATBFuse"])
        self.assertEqual(discover(request),
                         dict(HeadLightCenter="HeadLightCenter", LowHorn="HornLow", HighHorn="HornHigh",
                              TrainLights="TrainLights", Headlights="HeadlightsProxy",
                              CabLightDoor="CabLightDoor", ATBFuse="ATBFuse"))

    def test_active_end(self):
        request = Cab(["Throttle_F", "Throttle_B", "B_AutoBrake (Irregular Lever)",
                       "F_AutoBrake (Irregular Lever)", "BrakeKeyF", "BrakeKeyB",
                       "CabLights_F", "CabLights_B", "PZB_Acknowledge_F", "PZB_Acknowledge_B"])
        self.assertEqual(discover(request, cab=""), {})
        self.assertEqual(len(request.calls), 1)
        request.routes["get/" + CAB_PATHS[0]] = {"Values": {"bFront": False, "bBack": False}}
        request.routes["get/" + CAB_PATHS[1]] = {"Values": {"bFront": False, "bBack": True}}
        self.assertEqual(discover(request),
                         dict(Throttle="Throttle_B", TrainBrake="B_AutoBrake (Irregular Lever)",
                              BrakeKey="BrakeKeyB", CabLight="CabLights_B", PZBAck="PZB_Acknowledge_B"))
        self.assertEqual(discover(request, cab="F")["BrakeKey"], "BrakeKeyF")
        self.assertEqual(get_active_cab(request), "B")
        self.assertEqual(get_active_cab(request, include_node=True), ("B", ""))
        for val in (None, {}, {"bFront": True, "bBack": True}, {"bFront": "false", "bBack": "true"}):
            self.assertEqual(cab_from_values(val), "")

    def test_driver_input_identifies_cab_when_direct_calls_fail(self):
        controls = ["Throttle_F", "Throttle_B", "TrainBrake_F", "TrainBrake_B", "CabLights_F", "CabLights_B"]
        request = Cab(controls, ["Throttle_F", "TrainBrake_F", "Reverser_F", "CabLights_F"])
        request.routes["get/" + CAB_PATHS[0]] = {"Values": {"bFront": False, "bBack": False}}
        self.assertEqual(get_active_cab(request), "F")
        self.assertEqual(get_active_cab(request, include_node=True), ("F", "Throttle_F"))
        self.assertEqual(discover(request)["CabLight"], "CabLights_F")
        for names, side in ((["Throttle_B", "Reverser_B"], "B"),
                            (["Throttle_F", "Throttle_B", "TrainBrake_B"], ""),
                            (["CabLights_B", "Headlight_B", "Throttle_B"], ""),
                            (["TrainBrake_F", "AutomaticBrake_F"], "")):
            request.routes["list/DriverInput"] = {"Nodes": [{"NodeName": name} for name in names]}
            self.assertEqual(get_active_cab(request), side)
            self.assertEqual(discover(request).get("CabLight"), "CabLights_B" if side else None)

    def test_driver_input_large_and_small_cabs(self):
        names = ["Reverser_IrregularLever", "TrainBrake_IrregularLever",
                 "Throttle_IrregularLever", "CabLights_PushButton"]
        large, small = [[end+"_"+name for name in names] for end in ("L","S")]
        for side, controls in [("S", small), ("L", large)]:
            request = Cab(large + small, controls)
            self.assertEqual(driver_cab(request, include_node=True), (side, controls[2]))
            self.assertEqual(get_active_cab(request), side)
            self.assertEqual(discover(request, cab=side)["CabLight"], controls[3])
        request = Cab([], ["Throttle_L", "Reverser_L"])
        self.assertEqual(driver_cab(request, include_node=True), ("", ""))
        self.assertEqual(driver_cab(request, lambda: True, True), ("", ""))

    def test_no_substring_or_hidden_roles(self):
        request = Cab(["BrakeHold", "TrainBrakeHandle", "MasterSwitch_F", "Fuse_Headlights",
                       "EmergencyPantograph", "PanUpTractionReset", "DSD", "Sifa", "Alerter",
                       "MotorWiperBlade", "AuxiliaryShunting", "Horn/Secondary", "Horn#extra",
                       "Throttle.InputValue", "Reverser?Value=0", "CabLight%2F", "AWS_Isolation",
                       "HeadlightsButtonReset", "MasterKey", "CabLight\n"])
        request.routes["get/" + ACTOR + "/MasterKey.Property.InputIdentifier"] = {
            "Values": {"identifier": "BrakeKey"}}
        self.assertEqual(discover(request), {})

    def test_driver_input_resolves_ambiguity(self):
        request = Cab(["TrainLights", "PassengerLighting", "ThrottleAndBrake", "Horn", "AWS_Reset",
                       "CabLight", "CabLights"], ["PassengerLighting", "Horn", "Ghost", "CabLight", "CabLights"])
        self.assertEqual(discover(request), dict(TrainLights="PassengerLighting", CombinedHandle="ThrottleAndBrake",
                                                 Horn="Horn", AWS="AWS_Reset"))
        self.assertEqual(len(request.calls), 2)

    def test_writes_require_explicit_permission(self):
        name = "PZB_Release_F (PushButton)"
        request = Cab([name])
        target = "list/" + ACTOR + "/" + quote(name, safe="")
        data = {"NodeName": name, "Endpoints": [{"Name": "InputValue", "Writable": False}]}
        request.routes[target] = data
        self.assertFalse(writable(request, name))
        data["Endpoints"][0]["Writable"] = True
        self.assertTrue(writable(request, name))
        self.assertFalse(writable(request, name, "Interacting"))
        self.assertFalse(writable(request, name, "Function.UnlockLeverRange"))
        self.assertFalse(writable(request, "../TrainBrake"))
        self.assertEqual([x[0] for x in request.calls], [target]*3)

    def test_small_budget_and_cancellation(self):
        names = ["InstrumentLightSwitch_PushButton", "MasterKey", "Wiper_B", "Wiper_F", "Horn"]
        request = Cab(names + [f"Panel_{n}" for n in range(900)], ["Horn"])
        request.routes["get/" + ACTOR + "/MasterKey.Property.InputIdentifier"] = {
            "Values": {"identifier": "MasterSwitch"}}
        self.assertEqual(discover(request), dict(InstrumentLights=names[0], MasterKey="MasterKey", Horn="Horn"))
        self.assertLessEqual(len(request.calls), 5)
        self.assertTrue(all(verb == "GET" and timeout <= .5 for _, verb, timeout in request.calls))
        request.calls.clear()
        self.assertEqual(discover(request, cancelled=lambda: True), {})
        self.assertFalse(request.calls)
        self.assertEqual(discover(request, cancelled=lambda: bool(request.calls)), {})
        self.assertEqual(len(request.calls), 1)

    def test_errors_and_incomplete_responses(self):
        request = Cab()
        for reply in (None, [], {"Nodes": None}, {"Result":"Error", "Nodes":[{"Name":"Throttle"}]},
                      {"Nodes":[{}, 1, None, {"Name":"Throttle", "Endpoints":[]}]}):
            request.routes["list/" + ACTOR] = reply
            self.assertEqual(discover(request), {})
        request.routes.clear()
        self.assertEqual(discover(request), {})


if __name__ == "__main__":
    unittest.main()
