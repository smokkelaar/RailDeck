"""Offline tests van de SNG-bestemmingskeuze."""
import unittest

if __package__:
    from .pis_demo import PracticePIS
else:
    from pis_demo import PracticePIS


class PracticePISTest(unittest.TestCase):
    def setUp(self):
        self.pis = PracticePIS()

    def press(self, *targets):
        for target in targets:
            self.assertTrue(self.pis.press(target))
        return self.pis.snapshot()

    def test_selectie_en_herstel_per_stel(self):
        initial = self.pis.snapshot()
        self.assertTrue(initial['pis_screen'] and initial['pis_cursor'])
        self.assertEqual(self.press('edit', 'restore', 'unit3', 'result:1'), initial)
        edit = self.press('unit2', 'unit1', 'edit', 'letter:Z')
        self.assertEqual(edit['pis_selected'], (1, 2))
        self.assertEqual(edit['pis_choices'], ('Zutphen', 'Zwolle'))
        done = self.press('result:2')
        self.assertEqual(done['pis_units'], ('Zwolle', 'Zwolle'))
        self.assertTrue(done['pis_manual'])
        self.assertFalse(done['pis_edit'] or done['pis_query'] or done['pis_choices'])
        first = self.press('unit2', 'restore')
        self.assertFalse(first['pis_manual'])
        self.assertEqual(first['pis_units'], (initial['pis_units'][0], 'Zwolle'))
        self.assertEqual(self.press('unit2', 'restore', 'unit1', 'unit2'), initial)

    def test_zoekvolgorde_en_annuleren(self):
        selected = self.press('unit1')
        a = self.press('edit', 'letter:A')
        self.assertEqual(a['pis_choices'], (
            'Arnhem Velperpoort', 'Arnhem Presikhaaf', 'Arnhem Centraal', 'Almelo',
            'Amersfoort Centraal', 'Amersfoort Schothorst', 'Amersfoort Vathorst',
            'Amsterdam Zuid', 'Almere Centrum', 'Alkmaar', 'Amsterdam Centraal', 'Assen'))
        self.assertEqual(self.press('letter:Z')['pis_choices'], ())
        self.assertEqual(self.press('result:1', 'backspace'), a)
        self.assertEqual(self.press('letter:S')['pis_choices'], ('Assen',))
        self.assertEqual(self.press('close'), selected)
        self.assertEqual(self.press('edit', 'letter:A', 'result:11')['pis_units'][0],
                         'Amsterdam Centraal')

    def test_raster_en_niet_instappen(self):
        editing = self.press('unit2', 'edit')
        self.assertEqual(len(editing['pis_choices']), 24)
        self.assertEqual(self.press('unit1', 'restore', 'result:0', 'result:25', 'result:X',
                                    'letter:AB', 'backspace'), editing)
        self.assertEqual(self.press('result:24')['pis_units'][1], editing['pis_choices'][23])
        blank = self.press('edit', 'blank')
        self.assertFalse(blank['pis_manual'] or blank['pis_edit'])
        self.assertEqual(blank['pis_units'][1], 'Niet instappen')
        self.assertTrue(self.press('unit1', 'edit', 'letter:G', 'result:1')['pis_manual'])


if __name__ == '__main__':
    unittest.main()
