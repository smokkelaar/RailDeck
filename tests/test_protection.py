import unittest
import steam_cab
from unittest.mock import patch, Mock

from profiles import CATALOG
from protection import for_cab, wiper_labels


class ProtectionTests(unittest.TestCase):
    def test_reminder_uses_normal_button_in_the_selected_cab(self):
        from cab import build
        mapping={'XC 220':'DRA','GWR 150/2':'DRA','TfW 150/2':'DRA',
                 '153 PRM':'{}_DRA_PushButton','153 Lite':'{}_DRA_PushButton',
                 '802 ×5':'DRA(PushButton)','802 ×9':'DRA(PushButton)','323 TTC':'DRA_Switch'}
        seen=set()
        for p in CATALOG:
            short=p['short']
            if short not in mapping:continue
            seen.add(short)
            for actor in p['aliases']:
                split=short.startswith('153')
                if split:
                    self.assertNotIn('DRASwitch',for_cab(actor,''))
                for side in (('L','S') if split else ('',)):
                    d={'_profile':p,'_special':{'DRASwitch':(0,1)},'speed':0.}
                    node=mapping[short].format(side)
                    self.assertEqual(for_cab(actor,side)['DRASwitch'],(node,(0,1)))
                    for state in (0,1):
                        d['DRASwitch']=state
                        key=build('safety',p,d)[16]
                        self.assertEqual(key.action,('set','DRASwitch',1-state))
                        self.assertEqual(key.active,bool(state))
                    d.pop('DRASwitch')
                    self.assertEqual(build('safety',p,d)[16].action,('key','PAGEDOWN'))
        self.assertEqual(seen,set(mapping))

    @patch('controller.active_game',return_value=True)
    @patch('controller.time.sleep')
    def test_reminder_set_reset_and_stale_press(self,delay,focus):
        from controller import Control
        state={'_special':{'DRASwitch':(0,1)},'speed':0.,'_id':('cab',),'DRASwitch':0}
        sim=Mock(snapshot=state,profile={'short':'XC 220'})
        sim.valid.return_value=True
        sim.read.side_effect=lambda n:state[n]
        sim.set.side_effect=lambda n,v:state.update({n:v})
        ctrl=Control(sim,Mock())
        self.addCleanup(ctrl.close)
        def send(value):ctrl.perform(16,('set','DRASwitch',value),state['_id'])
        send(1)
        send(1)
        sim.set.assert_called_once_with('DRASwitch',1)
        state['speed']=.05
        send(0)
        self.assertEqual(state['DRASwitch'],1)
        state['speed']=0.
        send(0)
        self.assertEqual(state['DRASwitch'],0)
        sim.set.reset_mock()
        focus.return_value=False
        send(1)
        sim.set.assert_not_called()

    def test_driver_wiper_on_both_153_desks(self):
        for p in CATALOG:
            if p['short'] not in ('153 PRM','153 Lite'):continue
            actor=p['aliases'][0]
            self.assertNotIn('Wipers',for_cab(actor,''))
            for side in ('L','S'):
                self.assertEqual(for_cab(actor,side)['Wipers'],(side+'_DriverWasher_IrregularLever',(.5,0,1)))
            self.assertEqual(wiper_labels(p['short']),('Uit','Langzaam','Snel'))

    def test_taurus_insert_and_off_are_separate_from_neutral(self):
        from cab import build
        from handles import direction_controls
        self.assertEqual(direction_controls('ÖBB 1116',''),{})
        train=next(p for p in CATALOG if p['short']=='ÖBB 1116')
        for side in ('F','B'):
            controls=direction_controls(train['short'],side)
            self.assertEqual(controls['MasterKey'],('ReverserHandle_'+side,(0,1)))
            self.assertEqual(controls['Reverser'],('Reverser_'+side,(0,.66,1,.33)))
            d=dict(_special={k:v[1] for k,v in controls.items()},MasterKey=1,Reverser=.660000026)
            start=build('opstart',train,d)
            self.assertEqual(start[8].action[:2],('step','MasterKey'))
            self.assertEqual(start[21].action,('set','Reverser',.33))
            ride=build('rijden',train,d)
            self.assertEqual(ride[17].action,('set','Reverser',.66))
            self.assertTrue(ride[17].active)

    def test_all_ice_cabs(self):
        expected = {
            'PZBSwitch': ('PZBIsolationSwitch', (0, 1)),
            'SifaSwitch': ('SifaIsolationSwitch', (0, 1)),
            'PZBAck': ('PZB_Acknowledge', (1, .5)),
            'PZBRelease': ('PZB_Release', (1, .5)),
            'PZBOverride': ('PZB_Override', (1, 0)),
            'Wipers': ('WiperControl', (0, .33, .66, 1)),
        }
        actors = [(a,p['short']) for p in CATALOG if p['short'] in ('ICE 3M', 'ICE T') for a in p['aliases']]
        self.assertGreaterEqual(len(actors), 6)
        for actor,train in actors:
            with self.subTest(actor=actor):
                self.assertEqual(for_cab(actor, ''), expected)
                self.assertEqual(for_cab(actor + '_123', 'B'), expected)

    def test_146_front_and_rear(self):
        for actor in ('RVM_DLG_DB_BR146-2_C', 'RVM_DRA_DB_BR146-2_C', 'RVM_TTC_BR146_C'):
            common = {'PZBSwitch': ('PZB_FuseControl', (0, 1)),
                      'SifaSwitch': ('Sifa_FuseControl', (0, 1))}
            self.assertEqual(for_cab(actor, ''), common)
            self.assertEqual(for_cab(actor, '?'), common)
            for cab in ('F', 'B'):
                self.assertEqual(for_cab(actor, cab), {
                    **common,
                    'ParkApply': ('ParkingBrake_Apply_' + cab, (1, 0)),
                    'ParkRelease': ('ParkingBrake_Release_' + cab, (1, 0)),
                    'PZBAck': ('PZB_Acknowledge_' + cab, (1, .5)),
                    'PZBRelease': ('PZB_Release_' + cab, (1, .5)),
                    'PZBOverride': ('PZB_Override_' + cab, (1, 0)),
                    'Wipers': ('WiperSwitch_' + cab, (0, .5, 1)),
                })

    def test_variant_and_centered_contacts(self):
        dlg = for_cab("Class'/foo.rvm_dlg_db_br442_t2_c_53'", '')
        dra = for_cab('RVM_DRA_DB_BR442_T2_C', '')
        self.assertEqual(dlg['PZBAck'], ('PZBAcknowledge', (1, 0)))
        self.assertEqual(dra['PZBAck'], ('PZBAcknowledge (IrregularLever)', (1, 0)))
        self.assertEqual(dra['SifaSwitch'], ('SifaIsolationSwitch (SimpleLever)', (0, 1)))
        self.assertEqual(for_cab('RVM_MKN_DB_BR111_C', 'B')['PZBOverride'],
                         ('PZB_Override_B', (1, .5)))
        self.assertEqual(for_cab('RVM_DLG_DB_766pbzfa_C', '')['PZBRelease'],
                         ('PZB_Release', (1, 0)))

    def test_inverted_protection_switches(self):
        for actor in ('RVM_DLG_DB_BR185_C', 'RVM_MKN_DB_BR185_C', 'RVM_DRA_MRCE_BR185-5_C'):
            actions = for_cab(actor, 'B')
            self.assertIn('PZBAck', actions)
            self.assertEqual(actions['PZBSwitch'], ('PZB_FuseControl', (1, 0)))
            self.assertEqual(actions['SifaSwitch'], ('Sifa_FuseControl', (1, 0)))
        taurus = for_cab('RVM_SBN_OBB_1116_C', 'B')
        self.assertIn('PZBRelease', taurus)
        self.assertNotIn('PZBOverride', taurus)
        self.assertEqual(taurus['PZBSwitch'], ('PZBLockSwitch(Isolation)', (1, 0)))
        self.assertEqual(taurus['SifaSwitch'], ('SifaSwitch', (0, 1)))
        for actor in ('RVM_TTC_Class323_DMS_A_C', 'RVM_TTC_Class323_DMS_B_C',
                      'RVM_RIV_XC_Class220_DMSL_C', 'RVM_RIV_XC_Class220_DMF_C'):
            actions = for_cab(actor, '')
            self.assertEqual(actions['AWSSwitch'], ('AWS_Isolation', (1, 0)))
            self.assertEqual(actions['DSDSwitch'], ('DSD_Isolation', (1, 0)))
        for actor in ('RVM_RIV_GWR_Class802_09_L_DPTF_5Car_C', 'RVM_RIV_GWR_Class802_01_A_DPTS_C'):
            actions = for_cab(actor, '')
            self.assertEqual(actions['AWSSwitch'], ('AWSIsolation(SimpleLever)', (1, 0)))
            self.assertEqual(actions['DSDSwitch'], ('DSDIsolation(SimpleLever)', (1, 0)))

    def test_avoid_unsupported_states(self):
        self.assertEqual(for_cab('RVM_DLG_DB_BR146-2_C_EXTRA', 'F'), {})
        self.assertEqual(for_cab(None, 'B'), {})
        self.assertEqual(wiper_labels('Basis'), ())

    def test_british_and_american(self):
        self.assertEqual(for_cab('RVM_GWR_Class150_DMSL_C', ''), {
            'AWSAck': ('AWS_Reset_PushButton', (1, 0)),
            'DSDSwitch': ('DSD_Iso', (0, 1)),
            'DRASwitch': ('DRA', (0, 1)),
            'ReleaseLeft': ('PassDoorRelease_L_PushButton', (1, 0)),
            'ReleaseRight': ('PassDoorRelease_R_PushButton', (1, 0)),
            'DoorClose': ('PassDoorClose_PushButton', (1, 0)),
            'Sander': ('Sanding_PushButton', (1, 0)),
            'Wipers': ('Wipers_IrregularLever', (.5, 1, 0)),
        })
        self.assertEqual(for_cab('RVM_SEH_EWS_Class66_C', ''), {})
        self.assertEqual(for_cab('RVM_SEH_EWS_Class66_C', 'B')['AWSAck'],
                         ('B_AWS_Acknowledgement (Push Button)', (1, 0)))
        self.assertEqual(for_cab('RVM_MRT_NJT_ALP-46_C', 'F')['AlertAck'],
                         ('AlerterAcknowledge_F', (1, 0)))

    def test_wiper_order_with_off_in_the_middle(self):
        for train, node, values in (
            ('XC 220', 'WindscreenWiper', (.333, 0, .666, 1)),
            ('ÖBB 4024', 'WiperSwitch', (1/3, 0, 2/3, 1)),
            ('GWR 150/2', 'Wipers_IrregularLever', (.5, 1, 0)),
            ('TfW 150/2', 'Wipers_IrregularLever', (.5, 1, 0)),
        ):
            labels = ('Uit', 'Langzaam', 'Snel') if len(values) == 3 else (
                'Uit', 'Interval', 'Langzaam', 'Snel')
            self.assertEqual(wiper_labels(train), labels)
            for actor in next(p for p in CATALOG if p['short'] == train)['aliases']:
                self.assertEqual(for_cab(actor, '')['Wipers'], (node, values))

    def test_wipers_driver_side(self):
        for actor in ('RVM_MKN_DB_BR111_C', 'RVM_MRT_NJT_ALP-46_C'):
            self.assertNotIn('Wipers', for_cab(actor, ''))
        for end in ('F', 'B'):
            self.assertEqual(for_cab('RVM_MKN_DB_BR111_C', end)['Wipers'],
                             ('WiperSwitch_' + end + 'R', (0, .25, .5, .75, 1)))
            self.assertEqual(for_cab('RVM_MRT_NJT_ALP-46_C', end)['Wipers'],
                             ('WindshieldWiperRight_' + end, (0, .333, .666, 1)))
        self.assertEqual(wiper_labels('BR 111'), ('Parkeer', 'Uit', 'Continu', 'Int. snel', 'Int. traag'))
        self.assertEqual(for_cab('RVM_TTC_NJT_BiLevels_CabCar_C', '')['Wipers'],
                         ('WiperRight', (0, .5, 1)))

    def test_wipers_802_speed_and_labels(self):
        for train in ('802 ×5', '802 ×9'):
            self.assertEqual(wiper_labels(train), ('Uit', '5', '10', '25', '40', '60'))
            for actor in next(p for p in CATALOG if p['short'] == train)['aliases']:
                self.assertEqual(for_cab(actor, '')['Wipers'],
                                 ('WindscreenWiperSpeed(IrregularLever)', (0, .2, .4, .6, .8, 1)))

    def test_all_profiles_contract(self):
        for profile in CATALOG:
            for actor in profile['aliases']:
                for cab in ('F', 'B', ''):
                    with self.subTest(actor=actor, cab=cab):
                        actions = for_cab(actor, cab)
                        if profile['region'] == 'NL':
                            self.assertEqual(actions, {})
                        for role, (node, values) in actions.items():
                            if '/' in node:self.assertEqual(node,'AWS/TPWS_Reset')
                            self.assertIsInstance(values, tuple)
                            if role in steam_cab.ROLES:
                                self.assertEqual(profile['short'],'8F TTC')
                                self.assertEqual(node,role)
                                self.assertEqual(values[0],0)
                                self.assertEqual(values[-1],1)
                            elif role=='SteamSand':
                                self.assertEqual(profile['short'],'8F TTC')
                                self.assertEqual(node,'Sander')
                                self.assertEqual(values,(-1,0,1))
                                self.assertNotIn('Sander',actions)
                            elif role in ('Wipers','WiperLeft','WiperRight'):
                                labels = wiper_labels(profile['short'])
                                self.assertEqual(len(values), len(set(values)))
                                self.assertEqual(len(values), len(labels))
                                self.assertTrue(all(0 < len(label) <= 11 for label in labels))
                                self.assertIn(labels[0], ('Uit', 'Parkeer'))
                                self.assertGreaterEqual(len(values), 2)
                            elif role=='DoorSide':
                                self.assertEqual(profile['short'],'ÖBB 4024')
                                self.assertEqual(node,'DoorsSideSelectionSwitch')
                                self.assertEqual(values,(0,.25,.5,.75,1))
                            elif role=='Bell':
                                self.assertEqual(profile['region'],'US')
                                self.assertIn(node,('Bell','UndercarBell','Bell_F','Bell_B'))
                                self.assertEqual(values,(0,1))
                            elif role in ('USLead','USFreight'):
                                self.assertIn(profile['short'],('GP38-2','SD40-2','SD40 TTC','AC4400'))
                                self.assertEqual(values,{'SD40-2':(0,1,2),'SD40 TTC':(0,1,2),'AC4400':(0,1)}.get(profile['short'],(0,.5,1)))
                            elif role=='PantoSwitch':
                                self.assertEqual(profile['short'],'ALP-45DP')
                                self.assertEqual((node,values),('PantographSwitch',(0,.5,1)))
                            elif role=='USCabSetup':
                                self.assertIn(profile['short'],('Rotem','Palm Cloud'))
                                self.assertEqual((node,values),('CabSetup',(0,1)))
                            elif role in ('USCutIn','USEngineRun','USGenerator','USTraction','USControl'):
                                self.assertIn(profile['short'],('CTC-3','Arrow III','HSP46','F40PH','NJT ML',
                                                                'SD40 TTC','Rotem','Palm Cloud','GP38-2','AC4400','SD40-2'))
                                self.assertEqual(values,(0,1))
                            elif role in ('DSDSwitch', 'PZBSwitch', 'SifaSwitch', 'AWSSwitch','EmergencyValve','DRASwitch'):
                                self.assertIn(values, ((0, 1), (1, 0)))
                            else:
                                self.assertIn(role, ('PZBAck', 'PZBRelease', 'PZBOverride',
                                                     'AlertAck', 'AWSAck','ParkApply','ParkRelease','USCutInButton',
                                                     'ReleaseLeft','ReleaseRight','DoorClose','CloseLeft','CloseRight','Sander'))
                                self.assertIn(values, ((1, 0), (1, .5)))


if __name__ == '__main__':
    unittest.main()
