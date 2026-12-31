import unittest

from profiles import CATALOG
from signals_cab import for_cab


class CabSignalsTests(unittest.TestCase):
    def test_ice_and_146_centered_rocker(self):
        for actor in ('RVM_KAH_DB_ICE3M_EndCar-5_C', 'RVM_MKN_DB_ICE3M_EndCar-0_C',
                      'RVM_DLG_DB_BR411_TW_5_C'):
            self.assertEqual(for_cab(actor, ''), {
                'HornHigh': ('Horn', (1, .5)), 'HornLow': ('Horn', (0, .5))})
        for actor in ('RVM_DLG_DB_BR146-2_C', 'RVM_DRA_DB_BR146-2_C', 'RVM_TTC_BR146_C'):
            self.assertEqual(for_cab(actor, ''), {})
            self.assertEqual(for_cab(actor, '?'), {})
            for cab in ('F', 'B'):
                node = 'Horn_' + cab + 'R'
                self.assertEqual(for_cab(actor, cab), {
                    'HornHigh': (node, (1, .5)), 'HornLow': (node, (0, .5))})

    def test_separate_pushbuttons(self):
        dlg = for_cab("Class'/foo.rvm_dlg_db_br442_t1_c_132'", '')
        self.assertEqual(dlg, {'HornHigh': ('HornHigh', (1, 0)), 'HornLow': ('HornLow', (1, 0))})
        for actor in ('RVM_KAH_DB_BR442_T2_C', 'RVM_DRA_DB_BR442_T1_C'):
            self.assertEqual(for_cab(actor, ''), {
                'HornHigh': ('HornHigh (Push Button)', (1, 0)),
                'HornLow': ('HornLow (Push Button)', (1, 0))})
        self.assertEqual(for_cab('RVM_SBN_OBB_4024_T1_C', ''), {
            'HornHigh': ('HornButtonH', (1, 0)), 'HornLow': ('HornButtonT', (1, 0))})

    def test_british_polarity_and_range(self):
        self.assertEqual(for_cab('RVM_GWR_Class150_DMSL_C', ''), {
            'HornHigh': ('WarningHorn', (1, .5)), 'HornLow': ('WarningHorn', (0, .5)),
            'Buzzer': ('Signal_Cab_PushButton', (1, 0))})
        self.assertEqual(for_cab('RVM_TTC_Class323_DMS_A_C', ''), {
            'HornHigh': ('Horn', (0, .5)), 'HornLow': ('Horn', (1, .5)),
            'Buzzer': ('DoorControlPanel_Buzzer_L', (1, 0))})
        self.assertEqual(for_cab('RVM_RIV_XC_Class220_DMSL_C', ''), {
            'HornHigh': ('Horn_L', (1, 0)), 'HornLow': ('Horn_L', (-1, 0)),
            'Buzzer': ('CabSignalBuzzer', (1, 0))})
        self.assertEqual(for_cab('RVM_BKR_LUL_72Stock_DM_Mk2_32_C', ''), {
            'HornHigh': ('WhistleLever', (-1, 0)), 'HornLow': ('WhistleLever', (1, 0))})
        self.assertEqual(for_cab('RVM_SEH_EWS_Class66_C', ''), {})
        self.assertEqual(for_cab('RVM_SEH_EWS_Class66_C', 'B')['HornHigh'],
                         ('EngineersHorn_B (Irregular Lever)', (1, .5)))

    def test_momentary_only(self):
        self.assertEqual(for_cab('RVM_BOW_MBTA_F40PH-3C_C',''),
                         {'HornHigh': ('Horn', (1, 0)), 'SequenceHorn': ('Horn', (-1, 0))})
        for line in ('BPE','BOW'):
            self.assertEqual(for_cab(f'RVM_{line}_MBTA_HSP46_C', ''),
                             {'HornHigh': ('Horn_FR', (1, .5)), 'SequenceHorn': ('Horn_FR', (0, .5))})
        self.assertEqual(for_cab('RVM_BPE_MBTA_DoubleDeckCars_CabCar_C', ''),
                         {'HornHigh': ('Horn', (1, 0))})
        self.assertEqual(for_cab('RVM_TTC_8F_Engine_C', ''), {'HornHigh': ('Whistle', (1, 0))})
        self.assertEqual(for_cab('RVM_DRA_DB_BR143_C', 'F')['Buzzer'], ('SignalDevice_FR', (1, 0)))
        self.assertNotIn('Buzzer', for_cab('RVM_DLG_DB_BR143_C', 'F'))

    def test_leave_ambiguous_controls_unmapped(self):
        for actor in (None, 'RVM_DLG_DB_BR146-2_C_EXTRA', 'RVM_TFW_Class153_PRM_C',
                      'RVM_DLG_DB_BR294_C', 'RVM_DLG_DBB_BR363_C',
                      'RVM_MKN_DB_BR425_Cab_Base_C'):
            self.assertEqual(for_cab(actor, 'F'), {})

    def test_contact_contract(self):
        for profile in CATALOG:
            for actor in profile['aliases']:
                for cab in ('F', 'B', ''):
                    with self.subTest(actor=actor, cab=cab):
                        contacts = for_cab(actor, cab)
                        if profile['region'] == 'NL':
                            self.assertEqual(contacts, {})
                        self.assertLessEqual(set(contacts), {'HornHigh', 'HornLow', 'Buzzer','SequenceHorn'})
                        for node, (down, rest) in contacts.values():
                            self.assertNotIn('/', node)
                            self.assertNotEqual(down, rest)
                            self.assertIn(rest, (0, .5))
                        if 'HornLow' in contacts:
                            high, (up, neutral) = contacts['HornHigh']
                            low, (down, rest) = contacts['HornLow']
                            if high == low:
                                self.assertEqual(neutral, rest)
                                self.assertEqual((up + down) / 2, neutral)
                            else:
                                self.assertEqual((up, neutral, down, rest), (1, 0, 1, 0))


if __name__ == '__main__':
    unittest.main()
