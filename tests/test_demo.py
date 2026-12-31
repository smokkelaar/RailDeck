"""Offline tests. No driver, simulator, network, OS tools or hardware needed."""
import unittest

from demo import Demo


ICM = dict(name='Koploper', kind='emu', vmax=140, safety='ATB', icm=True, freight=False)
OTHER = dict(name='Express', kind='electric', vmax=200, safety='PZB', icm=False, freight=False)


class TestDemo(unittest.TestCase):
    def test_voyager_key_direction_and_brake_from_the_deck(self):
        from cab import build, CATALOG
        profile=next(p for p in CATALOG if p['short']=='XC 220')
        sim=Demo(profile)
        d=sim.snapshot
        def tap(page, index):
            return sim.press(index,build(page,profile,d)[index].action)

        self.assertEqual(tap('rijden',17),'Min. rem')
        self.assertEqual(tap('opstart',8),'Max. rem')
        for page,i in [('rijden',22),('rijden',17),('opstart',21),('opstart',12),('opstart',8)]:
            self.assertEqual(tap(page,i),'')
        self.assertEqual(d['MasterKey'],0)
        self.assertTrue(d['VoyagerOff'])
        self.assertEqual(tap('opstart',9),'Sleutel')
        self.assertEqual(tap('opstart',8),'')
        self.assertEqual(tap('opstart',9),'')
        for i,v in [(17,.5),(18,0),(17,.5),(16,1)]:
            self.assertEqual(tap('rijden',i),'')
            self.assertEqual(d['Reverser'],v)
            self.assertFalse(d['VoyagerOff'])
        self.assertEqual(tap('rijden',29),'')
        sim.tick(4)
        self.assertEqual(tap('rijden',25),'')
        sim.tick(5)
        self.assertGreater(d['speed'],0)
        for page,i in [('rijden',17),('opstart',21),('opstart',9),('opstart',12),('opstart',8)]:
            self.assertEqual(tap(page,i),'Sta stil')
        self.assertEqual(d['TrainBrake'],0)

    def test_locked_traction_explains_the_active_brake(self):
        for field,message in [('LocoBrake','Locrem'),('DynamicBrake','Dyn. rem')]:
            sim=Demo(OTHER)
            sim.press(8,('set',field,.5))
            self.assertGreater(sim.snapshot['volts'],0)
            self.assertEqual(sim.press(25,('key','A')),message)
            self.assertEqual(sim.snapshot['Throttle'],0)

    def test_deck_back_returns_without_pausing_practice(self):
        from desk import Desk
        desk=Desk()
        self.addCleanup(desk.close)
        desk.goto('deck')
        desk.down(21)
        desk.up(21)
        self.assertEqual(desk.page,'menu')
        self.assertFalse(desk.d['paused'])

    def test_motion_and_meters(self):
        for kind in ('emu','electric','diesel','dmu','steam','metro','cab'):
            with self.subTest(kind=kind):
                sim = Demo(dict(OTHER, kind=kind))
                d = sim.snapshot
                self.assertEqual(d['TrainBrake'],0)
                self.assertFalse(d['lock'])
                sim.press(1,('key','A'))
                self.assertGreater(d['amps'],0)
                sim.tick(9)
                self.assertGreater(d['speed'],0)
                self.assertGreater(d['km'],0)
                self.assertEqual(d['km'],d['distance']/1000)
                self.assertEqual(sim.press(2,('key','S')),'Sta stil')
                sim.press(3,('emergency',))
                self.assertEqual(d['Throttle'],0)
                sim.tick(10)
                self.assertEqual(d['speed'],0)
                self.assertLess(d['BP'],.1)
                self.assertGreater(d['BrakeCylinder1'],4)
                sim.press(4,('brake_release',))
                self.assertEqual(d['TrainBrake'],0)
                sim.tick(6)
                self.assertGreater(d['BP'],4.9)
                self.assertFalse(d['lock'])

    def test_doors_direction_and_freight(self):
        sim = Demo(OTHER)
        sim.press(8,('key','Y'))
        self.assertEqual(sim.snapshot['PassengerDoor_FL'],1)
        self.assertFalse(sim.snapshot['PassengerDoor_FR'])
        self.assertEqual(sim.press(25,('key','A')),'Deur open')
        sim.press(8,('key','Y'))
        sim.press(17,('key','S'))
        sim.press(18,('key','S'))
        sim.press(25,('key','A'))
        sim.tick(6)
        self.assertLess(sim.snapshot['speed'],0)
        self.assertGreater(sim.snapshot['distance'],0)
        self.assertEqual(sim.press(9,('key','U')),'Sta stil')
        freight = Demo(dict(OTHER,freight=True))
        freight.press(9,('key','U'))
        self.assertFalse(freight.snapshot['doors'])

    def test_icm_brake_detents_and_fill(self):
        sim = Demo(ICM)
        d = sim.snapshot
        self.assertEqual(d['TrainBrake'],.3)
        values = (.3,.4,.467,.534,.601,.668,.735,.8)
        for value in values[1:]:
            sim.press(28,('step','TrainBrake',values,1,False))
            self.assertEqual(d['TrainBrake'],value)
        sim.press(23,('hold','TrainBrake',.2,.3))
        sim.press(31,('emergency',))
        sim.release(23)
        self.assertEqual(d['TrainBrake'],1)
        sim.press(27,('step','TrainBrake',values,-1,False))
        self.assertEqual(d['TrainBrake'],.8)
        sim.press(23,('hold','TrainBrake',.2,.3))
        self.assertEqual(d['TrainBrake'],.2)
        sim.release(23)
        self.assertEqual(d['TrainBrake'],.3)

    def test_icm_protection(self):
        sim = Demo(ICM)
        d = sim.snapshot
        sim.press(20,('enable_atb',))
        sim.press(20,('enable_atb',))
        self.assertTrue(d['atbrun'])
        self.assertEqual(round(d['atbhud']*3.6),60)
        sim.press(25,('set','Throttle',1))
        sim.tick(23)
        self.assertEqual(d['warning'],'Remmen')
        sim.tick(6)
        self.assertTrue(d['atbstop'])
        self.assertEqual(d['Throttle'],0)
        sim.tick(25)
        self.assertEqual(sim.press(21,('safety','release')),'Rem 7')
        sim.press(19,('set','TrainBrake',.8))
        sim.press(21,('hold','ATBRelease',1,0))
        sim.release(21)
        self.assertFalse(d['atbstop'])
        sim.press(29,('brake_release',))
        sim.tick(4)
        self.assertFalse(d['lock'])

    def test_generic_safety_and_deadman(self):
        sim = Demo(OTHER)
        d = sim.snapshot
        self.assertEqual(d['safety_name'],'PZB')
        sim.press(1,('key','CTRL+ENTER'))
        self.assertTrue(d['safety'])
        sim.press(1,('key','CTRL+SHIFT+ENTER'))
        sim.press(2,('key','A'))
        sim.press(2,('key','A'))
        sim.tick(28)
        self.assertTrue(d['alerter']['AleterState'])
        sim.press(30,('key','Q'))
        self.assertFalse(d['alerter']['AleterState'])
        sim.tick(43)
        self.assertTrue(d['atbstop'])
        sim.press(2,('safety','release'))
        self.assertFalse(d['atbstop'])
        sim.press(29,('brake_release',))
        self.assertEqual(d['TrainBrake'],0)

    def test_lights_and_switches(self):
        sim = Demo(ICM)
        d = sim.snapshot
        sim.press(1,('lights','sluit'))
        self.assertEqual([d['HeadLight'+side] for side in ('Left','Center','Right')],[0,0,0])
        sim.press(2,('night',))
        self.assertTrue(d['lit'])
        self.assertEqual(d['GaugeLightDimmer'],.3)
        sim.press(3,('hold','Pantograph',0,.5))
        sim.release(3)
        self.assertTrue(d['lock'])
        self.assertFalse(d['lit'])
        sim.press(4,('setup',))
        self.assertTrue(d['lit'])
        self.assertFalse(d['lock'])
        sim.press(5,('key','SPACE'))
        self.assertTrue(d['HornHigh'])
        sim.release(5)
        self.assertFalse(d['HornHigh'])

    def test_extra_controls(self):
        sim = Demo(OTHER)
        sim.press(1,('key','SHIFT+ENTER'))
        self.assertTrue(sim.snapshot['DeadManFuse'])
        sim.press(2,('step','NewControl',(0,.5,1),1,False))
        self.assertEqual(sim.snapshot['NewControl'],.5)
        sim.press(3,('set','SecondControl',.75))
        self.assertEqual(sim.snapshot['SecondControl'],.75)

    def test_clock_and_limits(self):
        sim = Demo(OTHER)
        sim.press(1,('set','Throttle',1))
        sim.press(2,('key','ESC'))
        sim.tick(90)
        self.assertEqual(sim.snapshot['distance'],0)
        sim.press(2,('key','ESC'))
        sim.tick(45)
        self.assertGreater(sim.snapshot['distance'],550)
        self.assertGreater(sim.snapshot['limit']['speedLimit']['value']*3.6,60)
        split = Demo(OTHER)
        split.press(1,('set','Throttle',1))
        for _ in range(450):
            split.tick(.1)
        self.assertAlmostEqual(sim.snapshot['distance'],split.snapshot['distance'])
        self.assertAlmostEqual(sim.snapshot['speed'],split.snapshot['speed'])


if __name__ == '__main__':
    unittest.main()
