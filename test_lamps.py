"""Verify light page invariants using only the shipped profile registry."""
import unittest

if __package__:
    from . import lamps, profiles
else:
    import lamps, profiles


class TestLighting(unittest.TestCase):
    def test_profile_rows(self):
        for profile in profiles.CATALOG:
            for actor in profile['aliases']:
                with self.subTest(actor=actor):
                    front = lamps.for_cab(actor,'F')
                    back = lamps.for_cab(actor,'B')
                    self.assertTrue(front)
                    self.assertTrue(back)
                    self.assertEqual(front,lamps.for_cab(actor+'_17','F'))
                    if front != back:
                        self.assertFalse(lamps.for_cab(actor,''))
                    for row in (front,back):
                        self.assertLessEqual(len(row),8)
                        for label,(node,values) in row.items():
                            self.assertLessEqual(len(label),11)
                            self.assertNotIn('/',node)
                            self.assertTrue(values)
                            self.assertTrue(all(0 <= v <= 1 for v in values))
                            if len(values) == 1:
                                self.assertNotEqual(values[0],lamps.rest(node))

    def test_unknown(self):
        self.assertEqual(lamps.for_cab('RVM_not_a_known_cab_C','F'),{})

    def test_rocker_and_buttons(self):
        def commands(short):
            profile = next(p for p in profiles.CATALOG if p['short']==short)
            return lamps.for_cab(profile['aliases'][0],'F')
        sng = commands('SNG 3')
        self.assertEqual(sng['Trein aan'][0],sng['Trein uit'][0])
        self.assertEqual(lamps.rest(sng['Trein aan'][0]),.5)
        cab = commands('DB 766')
        self.assertNotEqual(cab['Trein aan'][0],cab['Trein uit'][0])
        self.assertEqual(lamps.rest(cab['Trein uit'][0]),0)


if __name__ == '__main__':
    unittest.main()
