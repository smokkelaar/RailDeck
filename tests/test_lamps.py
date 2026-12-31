"""Verify light page invariants using only the shipped profile registry."""
import unittest

import lamps, locale_deck, locale_messages, profiles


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
                            if '/' in node:
                                self.assertEqual((profile['short'],node),('XC 220','Head/MarkerLights'))
                            self.assertTrue(values)
                            if profile['short']=='LU 1972' and label=='Cabine':
                                self.assertEqual(values,(0,-.5,-1,.5))
                            else:self.assertTrue(all(0 <= v <= 1 for v in values))
                            if len(values) == 1:
                                self.assertNotEqual(values[0],lamps.rest(node))

    def test_unknown(self):
        self.assertEqual(lamps.for_cab('RVM_not_a_known_cab_C','F'),{})

    def test_selector_feedback(self):
        examples = (
            ('LU 1972', 'Cabine', ('Uit','Links','Beide','Rechts')),
            ('ÖBB 4024', 'Seinen', ('Uit','Frontsein','Sluitsein','Front beide')),
            ('SNG 3', 'Seinen', ('Uit','Aan','Merklicht')),
            ('CTC-3', 'Seinen', ('Helder','Uit','Gedimd')),
            ('DB 766', 'Cabine', ('Bureau','Uit','Cabine')),
            ('BR 146.2', 'Cabine', ('Cabine','Uit','Bureau')),
            ('BR 185.5', 'Sterkte', ('Sein','Front dim','Front fel')),
            ('ICE T', 'Seinen', ('Uit','Gedimd','Normaal','Groot licht','Groot dim')),
            ('ICE 3M', 'Seinen', ('Uit','Gedimd','Normaal','Groot dim','Groot licht')),
            ('323 TTC', 'Seinen', ('Merklicht','Nacht','Uit','Dag')),
            ('XC 220', 'Seinen', ('Uit','Merklicht','Dag','Nacht','Dag res.','Nacht res.','Alarmsein','Sluitsein')),
            ('SD40 TTC', 'Sein voor', ('Uit','Gedimd','Middel','Fel','Fel + bij')),
        )
        for train, title, labels in examples:
            actor = next(p for p in profiles.CATALOG if p['short']==train)['aliases'][0]
            steps = lamps.for_cab(actor,'F')[title][1]
            with self.subTest(train=train, title=title):
                self.assertEqual([lamps.state(train,actor,title,steps,x) for x in steps],
                                 [(name,name!='Uit') for name in labels])

    def test_manual_positions_outside_the_deck_cycle(self):
        # Alternate off and warning positions remain readable without becoming
        # extra commands in the normal sequence.
        for train, title, value, expected in (
            ('802 ×5', 'Seinen', 1, ('Uit', False)),
            ('802 ×9', 'Seinen', .5, ('Uit', False)),
            ('GWR 150/2', 'Seinen', .75, ('Alarmsein', True)),
            ('SNG 3', 'Seinen', 1, ('Alarmsein', True)),
            ('BR 146.2', 'Seinen', 1, ('Frontsein', True)),
            ('BR 185.2', 'Seinen', .375, ('Alarm alle', True)),
            ('BR 185.5', 'Seinen', .5, ('Alarm merk', True)),
            ('BR 143', 'Bureau', 0, ('Aan', True)),
        ):
            actor = next(p for p in profiles.CATALOG if p['short']==train)['aliases'][0]
            steps = lamps.for_cab(actor,'F')[title][1]
            with self.subTest(train=train, value=value):
                self.assertNotIn(value,steps)
                self.assertEqual(lamps.state(train,actor,title,steps,value),expected)

    def test_generic_feedback_and_route_variants(self):
        self.assertIsNone(lamps.state('SNG 3',None,'Trein uit',(0,),.5))
        self.assertIsNone(lamps.state('SNG 3',None,'Leessterkte',(0,.2,.5,.8,1),.6))
        self.assertIsNone(lamps.state('SNG 3',None,'Cabine',(0,1),1))
        self.assertIsNone(lamps.state('ÖBB 4024',None,'Seinen',(2/3,1,1/3,0),None))
        for actor in next(p for p in profiles.CATALOG if p['short']=='BR 442')['aliases']:
            steps = lamps.for_cab(actor,'F')['Cabine'][1]
            first = 'Cabine' if actor.startswith('RVM_KAH_') else 'Aan'
            self.assertEqual(lamps.state('BR 442',actor,'Cabine',steps,0),(first,True))
            self.assertEqual(lamps.state('BR 442',actor,'Cabine',steps,.5),('Uit',False))

    def test_localized_positions(self):
        translations = {}
        for table in (locale_deck.ROWS,locale_messages.ROWS):
            for line in table.splitlines():
                if '|' in line:
                    row = line.split('|')
                    translations[row[0]] = row
        for p in profiles.CATALOG:
            for actor in p['aliases']:
                for side in ('F','B'):
                    for title,(_,steps) in lamps.for_cab(actor,side).items():
                        for value in steps:
                            feedback = lamps.state(p['short'],actor,title,steps,value)
                            if feedback is None:continue
                            label,active = feedback
                            with self.subTest(train=p['name'],title=title,label=label):
                                self.assertIs(type(active),bool)
                                self.assertLessEqual(len(label),11)
                                self.assertEqual(len(translations[label]),7)
                                self.assertTrue(all(translations[label]))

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
