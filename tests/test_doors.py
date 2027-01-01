"""Cab-relative passenger door feedback and shared XL/TSC-X controls."""
from unittest import TestCase
from unittest.mock import Mock, patch

import cab
from controller import Control
import doors
from profiles import CATALOG
from tools.train_catalog import snapshot


class PassengerDoors(TestCase):
    def test_menu_matches_last_scan_and_keeps_interlock_separate(self):
        p=next(p for p in CATALOG if p['short']=='802 ×5')
        d=snapshot(p,p['aliases'][0],'')
        d['DoorInterlock']=False
        state=dict(identity=d['_id'],indices=tuple(range(10)),counts=(0,)*9+(1,),
                   drivable=0,timestamp=0.,running=False)
        d['_door_scan']=state
        self.assertEqual(cab.build('menu',p,d)[13].action,('page','deuren'))
        keys=cab.build('deuren',p,d)
        self.assertEqual(keys[2].action,('door_scan',))
        self.assertEqual(keys[3].detail,'Niet vast')
        self.assertEqual(keys[4].action,('key','TAB'))
        self.assertEqual(keys[8].detail,'Dicht')
        self.assertEqual((keys[17].label,keys[17].detail),('Rijtuig 10','Open ×1'))
        self.assertFalse(any(k.action for k in keys[8:24]))
        for changes in (dict(speed=.2),dict(_door_scan=dict(state,identity=None))):
            page=cab.build('deuren',p,dict(d,**changes))
            self.assertFalse(any(k.label for k in page[8:24]))
        state.update(counts=(None,)*10)
        self.assertEqual(cab.build('deuren',p,d)[8].detail,'Onbekend')

    def test_demo_cannot_start_a_live_scan(self):
        from desk import Desk
        desk=Desk()
        self.addCleanup(desk.close)
        for p in CATALOG:
            if p['short'] not in doors.TRAINS:continue
            desk.practice(p)
            desk.down(13)
            desk.up(13)
            self.assertEqual(desk.page,'deuren')
            self.assertEqual(desk.keys()[2].label,'Demo')
            desk.down(4)
            desk.up(4)
            self.assertEqual(desk.keys()[8].detail,'Open')
            self.assertEqual(desk.keys()[9].detail,'Dicht')
            desk.down(2,('door_scan',))
            desk.up(2)
            self.assertIsNone(desk.door_scan)

    @patch('door_scan.DoorScan')
    def test_scanner_is_lazy_and_drops_results_on_movement_or_page_change(self,scan):
        from desk import Desk
        import time
        desk=Desk()
        self.addCleanup(desk.close)
        p=next(p for p in CATALOG if p['short']=='802 ×9')
        d=snapshot(p,p['aliases'][0],'')
        desk.demo=None
        desk.sim=Mock(snapshot=d,identity=d['_id'],status='Auto')
        desk.ctrl=Mock()
        desk.sim.valid.return_value=True
        scan.return_value.state.return_value={}
        desk.tick(time.monotonic())
        desk.down(13)
        desk.up(13)
        self.assertEqual(desk.keys()[2].action,('door_scan',))
        scan.assert_not_called()
        desk.down(2)
        desk.up(2)
        scan.return_value.start.assert_called_once_with()
        desk.ctrl.queue.assert_not_called()
        desk.sim.snapshot=dict(d,speed=.10)
        desk.tick(time.monotonic())
        scan.return_value.cancel.assert_called_once_with()
        desk.goto('menu')
        self.assertEqual(scan.return_value.cancel.call_count,2)
        desk.practice(p)
        scan.return_value.close.assert_called_once_with()

    def desks(self):
        for p in CATALOG:
            name=p['short']
            if name not in doors.TRAINS:continue
            for actor in p['aliases']:
                for side in (('L','S') if name.startswith('153') else ('',)):
                    yield p,actor,side,snapshot(p,actor,side)

    def test_feedback_per_cab(self):
        for p,actor,side,d in self.desks():
            with self.subTest(actor=actor,side=side):
                fields=doors.feedback(p['short'],side,'ACTOR')
                self.assertEqual(len(fields),5)
                for end in doors.ENDS:
                    prefix='Door_Passenger_' if side else 'PassengerDoor_'
                    self.assertEqual(fields['Door'+end],('ACTOR/'+prefix+end+'.InputValue','InputValue'))
                self.assertEqual(fields['DoorInterlock'][1],'HasInterlock?' if side else 'HasInterlock')
                self.assertIsNone(doors.pair(p['short'],dict(d,DoorBL=None)))
                self.assertIsNone(doors.pair(p['short'],dict(d,DoorBL=True)))
                self.assertIsNone(doors.pair(p['short'],dict(d,DoorBL=float('nan'))))
                self.assertIsNone(doors.pair(p['short'],dict(d,DoorInterlock=None)))
                self.assertIsNone(doors.pair(p['short'],dict(d,demo=True)))
                self.assertEqual(doors.pair(p['short'],d),(('ReleaseLeft',False),('ReleaseRight',False)))
                self.assertEqual(doors.pair(p['short'],dict(d,DoorFR=.82,DoorInterlock=False))[side!='S'][1],True)
        for train in ('153 PRM','153 Lite'):
            self.assertEqual(doors.controls(train,''),{})
            self.assertEqual(doors.feedback(train,'F','ACTOR'),{})

    @patch('controller.active_game',return_value=True)
    def test_side_specific_buttons_in_both_802_formations(self,focus):
        for p,actor,side,d in self.desks():
            if p['short'] not in doors.INTERCITY:continue
            with self.subTest(actor=actor):
                sim=Mock(profile=p,snapshot=d,springs=set(),nodes=d['_nodes'])
                sim.valid.return_value=True
                sim.read.side_effect=lambda n:d[n]
                ctrl=Control(sim,Mock())
                try:
                    for idx,tag in enumerate(('Left','Right')):
                        index=cab.TSC_MAP['doors_'+tag[0].lower()][1]
                        release=cab.build('rijden',p,d)[index].action
                        self.assertEqual(release,('hold','Release'+tag,1,0))
                        d.update(DoorInterlock=False)
                        d['DoorF'+tag[0]]=1
                        keys=cab.build('rijden',p,d)
                        self.assertFalse(keys[9-idx].action)
                        close=keys[index].action
                        self.assertEqual(close,('hold','Close'+tag,1,0))
                        ctrl.perform(index,release,d['_id'])
                        sim.set.assert_not_called()
                        ctrl.perform(index,close,d['_id'])
                        sim.set.assert_called_once_with('Close'+tag,1)
                        ctrl.release(index)
                        sim.set.reset_mock()
                        d['DoorF'+tag[0]]=0
                        d.update(DoorInterlock=True)
                        ctrl.perform(index,close,d['_id'])
                        sim.set.assert_not_called()
                        d['speed']=.08
                        ctrl.perform(index,release,d['_id'])
                        sim.set.assert_not_called()
                        d['speed']=0
                        ctrl.perform(index,release,d['_id'])
                        sim.set.assert_called_once_with('Release'+tag,1)
                        ctrl.release(index)
                        sim.set.reset_mock()
                finally:
                    ctrl.close()

    @patch('controller.active_game',return_value=True)
    def test_sprinter_releases_the_closed_side_only_from_the_doors_page(self,focus):
        for p,actor,side,d in self.desks():
            if p['short'] not in doors.SPRINTERS:continue
            with self.subTest(actor=actor,side=side):
                d['DoorInterlock']=False
                d['DoorFR']=d['DoorBR']=1
                opened=int(side!='S')
                role=doors.RELEASE[1-opened]
                release=('hold',role,1,0)
                page=cab.build('deuren',p,d)
                self.assertEqual(page[4+opened].action,('hold','DoorClose',1,0))
                self.assertEqual(page[5-opened].action,release)
                for key in cab.build('rijden',p,d)[8:10]:
                    self.assertEqual(key.action,('hold','DoorClose',1,0))
                sim=Mock(profile=p,snapshot=d,springs=set(),nodes=d['_nodes'])
                sim.valid.return_value=True
                sim.read.side_effect=lambda n:d[n]
                ctrl=Control(sim,Mock())
                try:
                    ctrl.perform(9-opened,release,d['_id'])
                    ctrl.perform(4+opened,('hold',doors.RELEASE[opened],1,0),d['_id'])
                    d['speed']=.08
                    ctrl.perform(5-opened,release,d['_id'])
                    sim.set.assert_not_called()
                    d['speed']=0
                    ctrl.perform(5-opened,release,d['_id'])
                    sim.set.assert_called_once_with(role,1)
                    ctrl.release(5-opened)
                finally:
                    ctrl.close()
